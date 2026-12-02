"""
crud.py - a small declarative CRUD engine.

Each management screen (Students, Courses, Exams, ...) is described by a `Resource`:
the table, primary key, form fields, list query, searchable columns, filters, optional
row-level scope (e.g. "only this instructor's courses") and lifecycle hooks.
`Resource.register()` adds four routes to a blueprint:

    GET  /<key>          list + search + filters + pagination
    POST /<key>/add      Add
    POST /<key>/update   Update
    POST /<key>/delete   Delete (optionally cascading dependent rows in one transaction)

All SQL is parameterised; identifiers (table / column names) come only from code configuration.
"""
import datetime
import math
import re

import mysql.connector
from flask import abort, flash, redirect, render_template, request, url_for

from db import next_id, query, transaction
from helpers import friendly_db_error, like_escape, normalize_rows
from security import hash_password

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TIME_RE = re.compile(r"^\d{2}:\d{2}(:\d{2})?$")


class ValidationError(Exception):
    """Raised by validators/hooks; shown to the user as a warning alert."""


class Field:
    def __init__(self, name, label, type="text", *, required=False, options=None, db=True,
                 placeholder="", help=None, readonly_on_edit=False, add_only=False, edit_only=False,
                 display=None, step=None, min=None, max=None, default=None, col=6,
                 depends_on=None, maxlength=None, minlength=None, edit_help=None):
        self.name = name
        self.label = label
        self.type = type                      # text|email|number|date|time|select|textarea|checkbox|password
        self.required = required
        self.options = options                # list or callable -> [(value, label)] or [{value,label,key,groups}]
        self.db = db                          # False => form-only value consumed by hooks
        self.placeholder = placeholder
        self.help = help
        self.edit_help = edit_help
        self.readonly_on_edit = readonly_on_edit
        self.add_only = add_only
        self.edit_only = edit_only
        self.display = display or name        # row column shown when read-only in the edit form
        self.step = step
        self.min = min
        self.max = max
        self.default = default
        self.col = col
        self.depends_on = depends_on          # filter this select's options by another select's value
        self.maxlength = maxlength
        self.minlength = minlength

    @property
    def is_select(self):
        return self.type == "select"

    def resolve_options(self):
        raw = self.options() if callable(self.options) else (self.options or [])
        out = []
        for o in raw:
            if isinstance(o, dict):
                out.append({"value": str(o["value"]), "label": str(o.get("label", o["value"])),
                            "key": o.get("key"), "groups": o.get("groups")})
            elif isinstance(o, (tuple, list)):
                out.append({"value": str(o[0]), "label": str(o[1] if len(o) > 1 else o[0]),
                            "key": None, "groups": None})
            else:
                out.append({"value": str(o), "label": str(o), "key": None, "groups": None})
        return out

    def default_value(self):
        return self.default() if callable(self.default) else self.default


def C(col, label, fmt="text", **extra):
    """Column definition for list tables."""
    return {"col": col, "label": label, "fmt": fmt, **extra}


def today():
    return datetime.date.today().isoformat()


class Resource:
    def __init__(self, key, *, title, singular, table, pk, fields, base_sql, columns, search,
                 order_by="1", icon="table", subtitle="", auto_increment=False, filters=None,
                 scope=None, cascade=None, cascade_label=None, delete_note=None, label_col=None,
                 validate=None, before_insert=None, after_insert=None, before_update=None,
                 after_update=None, before_delete=None, after_delete=None, extra_columns=(),
                 per_page=15, can_add=True, can_edit=True, can_delete=True):
        self.key = key
        self.title = title
        self.singular = singular
        self.table = table
        self.pk = [pk] if isinstance(pk, str) else list(pk)
        self.fields = fields
        self.base_sql = base_sql
        self.columns = columns
        self.search = search
        self.order_by = order_by
        self.icon = icon
        self.subtitle = subtitle
        self.auto_increment = auto_increment
        self.manual_pk = (not auto_increment) and len(self.pk) == 1
        self.filters = filters or []
        self.scope = scope
        self.cascade = cascade or []
        self.cascade_label = cascade_label or "Also remove dependent records"
        self.delete_note = delete_note
        self.label_col = label_col or self.pk[0]
        self.validate = validate
        self.before_insert = before_insert
        self.after_insert = after_insert
        self.before_update = before_update
        self.after_update = after_update
        self.before_delete = before_delete
        self.after_delete = after_delete
        self.db_columns = {f.name for f in fields if f.db} | set(extra_columns)
        self.per_page = per_page
        self.can_add = can_add
        self.can_edit = can_edit
        self.can_delete = can_delete
        self.bp_name = None

    # ------------------------------------------------------------------ routing
    def register(self, bp, decorators=()):
        def wrap(fn):
            for d in reversed(decorators):
                fn = d(fn)
            return fn
        bp.add_url_rule(f"/{self.key}", f"{self.key}_list", wrap(self.list_view), methods=["GET"])
        bp.add_url_rule(f"/{self.key}/add", f"{self.key}_add", wrap(self.add_view), methods=["POST"])
        bp.add_url_rule(f"/{self.key}/update", f"{self.key}_update", wrap(self.update_view), methods=["POST"])
        bp.add_url_rule(f"/{self.key}/delete", f"{self.key}_delete", wrap(self.delete_view), methods=["POST"])
        self.bp_name = bp.name
        return self

    def endpoint(self, action):
        return f"{self.bp_name}.{self.key}_{action}"

    def url(self, action):
        return url_for(self.endpoint(action))

    # ------------------------------------------------------------------ helpers
    def _scope(self):
        if not self.scope:
            return None, []
        sql, params = self.scope()
        return sql, list(params)

    def _pk_where(self, alias=""):
        prefix = f"{alias}." if alias else ""
        return " AND ".join(f"{prefix}`{c}` = %s" for c in self.pk)

    def _next(self):
        nxt = request.form.get("_next", "")
        if nxt.startswith("/") and not nxt.startswith("//") and "\\" not in nxt:
            return nxt
        return self.url("list")

    def _pk_from_form(self):
        values = []
        for c in self.pk:
            try:
                values.append(int(request.form.get(f"pk_{c}", "").strip()))
            except ValueError:
                abort(400)
        return values

    def fetch_scoped(self, pk_values):
        """Return the list-row for this PK only if it is inside the current user's scope."""
        where = [self._pk_where("t")]
        params = list(pk_values)
        ssql, sparams = self._scope()
        if ssql:
            where.append(f"({ssql})")
            params += sparams
        return query(f"SELECT * FROM ({self.base_sql}) AS t WHERE {' AND '.join(where)}", params, one=True)

    def _collect(self, mode):
        """Read + validate submitted form values for 'add' or 'edit'."""
        data = {}
        for f in self.fields:
            if mode == "add" and f.edit_only:
                continue
            if mode == "edit" and (f.add_only or f.readonly_on_edit or f.name in self.pk):
                continue
            if f.type == "checkbox":
                data[f.name] = 1 if request.form.get(f.name) in ("1", "on", "true") else 0
                continue
            raw = (request.form.get(f.name) or "").strip()
            if f.type == "password":
                if not raw:
                    if mode == "add" and f.required:
                        raise ValidationError(f"{f.label} is required.")
                    continue                                   # blank on edit => keep current password
                if f.minlength and len(raw) < f.minlength:
                    raise ValidationError(f"{f.label} must be at least {f.minlength} characters.")
                data[f.name] = hash_password(raw)              # stored as salted PBKDF2
                continue
            if raw == "":
                auto_pk = mode == "add" and self.manual_pk and f.name in self.pk
                if f.required and not auto_pk:
                    raise ValidationError(f"{f.label} is required.")
                data[f.name] = None
                continue
            if f.maxlength and len(raw) > f.maxlength:
                raise ValidationError(f"{f.label} must be at most {f.maxlength} characters.")
            if f.type == "number":
                try:
                    val = float(raw) if (f.step and str(f.step) not in ("1", "any")) else int(raw)
                except ValueError:
                    raise ValidationError(f"{f.label} must be a valid number.")
                if f.min is not None and val < f.min:
                    raise ValidationError(f"{f.label} must be at least {f.min}.")
                if f.max is not None and val > f.max:
                    raise ValidationError(f"{f.label} must be at most {f.max}.")
                data[f.name] = val
            elif f.type == "email":
                if not EMAIL_RE.match(raw):
                    raise ValidationError(f"{f.label} must be a valid email address.")
                data[f.name] = raw.lower()
            elif f.type == "date":
                try:
                    datetime.date.fromisoformat(raw)
                except ValueError:
                    raise ValidationError(f"{f.label} must be a valid date (YYYY-MM-DD).")
                data[f.name] = raw
            elif f.type == "time":
                if not TIME_RE.match(raw):
                    raise ValidationError(f"{f.label} must be a valid time (HH:MM).")
                data[f.name] = raw[:5]
            elif f.type == "select":
                # Whitelist: value must be one of the options visible to THIS user (enforces scope).
                if raw not in {o["value"] for o in f.resolve_options()}:
                    raise ValidationError(f"Please choose a valid {f.label}.")
                data[f.name] = raw
            else:
                data[f.name] = raw
        return data

    # ------------------------------------------------------------------ views
    def list_view(self):
        q = request.args.get("q", "").strip()[:100]
        try:
            page = max(1, int(request.args.get("page", 1)))
        except ValueError:
            page = 1

        where, params = [], []
        ssql, sparams = self._scope()
        if ssql:
            where.append(f"({ssql})")
            params += sparams
        if q and self.search:
            like = f"%{like_escape(q)}%"
            where.append("(" + " OR ".join(f"CAST(t.`{c}` AS CHAR) LIKE %s" for c in self.search) + ")")
            params += [like] * len(self.search)

        filters_ctx, any_filter = [], bool(q)
        for flt in self.filters:
            value = request.args.get(flt["param"], "").strip()
            options = flt["options"]() if callable(flt["options"]) else flt["options"]
            options = [o if isinstance(o, (tuple, list)) else (o, o) for o in options]
            if value:
                where.append(f"t.`{flt['column']}` = %s")
                params.append(value)
                any_filter = True
            filters_ctx.append({**flt, "options": options, "value": value})

        wsql = (" WHERE " + " AND ".join(where)) if where else ""
        inner = f"SELECT * FROM ({self.base_sql}) AS t{wsql}"
        total = query(f"SELECT COUNT(*) AS n FROM ({inner}) AS c", params, one=True)["n"]
        pages = max(1, math.ceil(total / self.per_page))
        page = min(page, pages)
        rows = normalize_rows(query(f"{inner} ORDER BY {self.order_by} LIMIT %s OFFSET %s",
                                    params + [self.per_page, (page - 1) * self.per_page]))
        field_options = {f.name: f.resolve_options() for f in self.fields if f.is_select}
        return render_template(
            "crud.html", r=self, rows=rows, total=total, page=page, pages=pages, q=q,
            filters=filters_ctx, any_filter=any_filter, field_options=field_options,
            next_url=request.full_path,
        )

    def add_view(self):
        if not self.can_add:
            abort(403)
        try:
            data = self._collect("add")
            with transaction() as cur:
                if self.validate:
                    self.validate(cur, data, "add", None)
                if self.manual_pk and data.get(self.pk[0]) is None:
                    data[self.pk[0]] = next_id(cur, self.table, self.pk[0])   # COALESCE(MAX)+1
                if self.before_insert:
                    self.before_insert(cur, data)
                cols = [c for c in data if c in self.db_columns]
                cur.execute(
                    f"INSERT INTO `{self.table}` ({', '.join(f'`{c}`' for c in cols)}) "
                    f"VALUES ({', '.join(['%s'] * len(cols))})",
                    [data[c] for c in cols],
                )
                new_id = cur.lastrowid if self.auto_increment else (data.get(self.pk[0]) if self.manual_pk else None)
                if self.after_insert:
                    self.after_insert(cur, data, new_id)
            flash(f"{self.singular} added successfully" + (f" (ID {new_id})." if new_id else "."), "success")
        except ValidationError as exc:
            flash(str(exc), "warning")
        except mysql.connector.Error as exc:
            flash(friendly_db_error(exc), "danger")
        return redirect(self._next())

    def update_view(self):
        if not self.can_edit:
            abort(403)
        pk_values = self._pk_from_form()
        row = self.fetch_scoped(pk_values)
        if not row:
            flash(f"{self.singular} not found, or you do not have permission to modify it.", "danger")
            return redirect(self._next())
        try:
            data = self._collect("edit")
            with transaction() as cur:
                if self.validate:
                    self.validate(cur, data, "edit", row)
                if self.before_update:
                    self.before_update(cur, row, data)
                cols = [c for c in data if c in self.db_columns and c not in self.pk]
                if cols:
                    cur.execute(
                        f"UPDATE `{self.table}` SET {', '.join(f'`{c}` = %s' for c in cols)} "
                        f"WHERE {self._pk_where()}",
                        [data[c] for c in cols] + pk_values,
                    )
                if self.after_update:
                    self.after_update(cur, row, data)
            flash(f"{self.singular} updated successfully.", "success")
        except ValidationError as exc:
            flash(str(exc), "warning")
        except mysql.connector.Error as exc:
            flash(friendly_db_error(exc), "danger")
        return redirect(self._next())

    def delete_view(self):
        if not self.can_delete:
            abort(403)
        pk_values = self._pk_from_form()
        row = self.fetch_scoped(pk_values)
        if not row:
            flash(f"{self.singular} not found, or you do not have permission to delete it.", "danger")
            return redirect(self._next())
        cascade = bool(self.cascade) and request.form.get("cascade") == "1"
        try:
            with transaction() as cur:
                if self.before_delete:
                    self.before_delete(cur, row, cascade)
                if cascade:
                    for sql in self.cascade:
                        cur.execute(sql, [pk_values[0]] * sql.count("%s"))
                cur.execute(f"DELETE FROM `{self.table}` WHERE {self._pk_where()}", pk_values)
                if self.after_delete:
                    self.after_delete(cur, row, cascade)
            flash(f"{self.singular} deleted successfully" + (" (dependent records handled)." if cascade else "."),
                  "success")
        except ValidationError as exc:
            flash(str(exc), "warning")
        except mysql.connector.IntegrityError as exc:
            msg = friendly_db_error(exc)
            if self.cascade and exc.errno in (1451, 1217):
                msg += f' Tick "{self.cascade_label}" in the delete dialog to handle them safely.'
            flash(msg, "danger")
        except mysql.connector.Error as exc:
            flash(friendly_db_error(exc), "danger")
        return redirect(self._next())

