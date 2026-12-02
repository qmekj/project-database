/* University Management System - client helpers (no framework, Bootstrap 5 only). */
(function () {
  "use strict";

  /* ---------- Dependent selects: filter <select data-depends-on="X"> by the value of field X ---------- */
  function applyDependency(form) {
    form.querySelectorAll("select[data-depends-on]").forEach(function (child) {
      var parent = form.querySelector('[name="' + child.dataset.dependsOn + '"]');
      if (!parent) return;
      var opt = parent.options ? parent.options[parent.selectedIndex] : null;
      var key = opt ? (opt.dataset.key || opt.value) : "";
      var currentStillValid = false;
      Array.prototype.forEach.call(child.options, function (o) {
        if (!o.value) { o.hidden = false; o.disabled = false; return; }
        var groups = (o.dataset.groups || "").split(" ");
        var show = !key || groups.indexOf(String(key)) !== -1;
        o.hidden = !show; o.disabled = !show;
        if (show && o.selected) currentStillValid = true;
      });
      if (!currentStillValid) child.value = "";
    });
  }

  document.querySelectorAll("form").forEach(function (form) {
    if (!form.querySelector("select[data-depends-on]")) return;
    form.querySelectorAll("select[data-depends-on]").forEach(function (child) {
      var parent = form.querySelector('[name="' + child.dataset.dependsOn + '"]');
      if (parent) parent.addEventListener("change", function () { applyDependency(form); });
    });
    applyDependency(form);
  });

  /* ---------- Edit / Delete modals: populate from the clicked row's JSON ---------- */
  document.querySelectorAll(".js-row-modal").forEach(function (modal) {
    modal.addEventListener("show.bs.modal", function (event) {
      var trigger = event.relatedTarget;
      if (!trigger || !trigger.dataset.row) return;
      var row;
      try { row = JSON.parse(trigger.dataset.row); } catch (e) { return; }

      modal.querySelectorAll("[data-col]").forEach(function (el) {
        var value = row[el.dataset.col];
        if (el.type === "checkbox") {
          el.checked = value === 1 || value === "1" || value === true;
        } else {
          el.value = (value === null || value === undefined) ? "" : value;
        }
      });
      modal.querySelectorAll("[data-text-col]").forEach(function (el) {
        var v = row[el.dataset.textCol];
        el.textContent = (v === null || v === undefined) ? "" : v;
      });
      modal.querySelectorAll('input[type="password"]').forEach(function (el) { el.value = ""; });
      var cascade = modal.querySelector('input[name="cascade"]');
      if (cascade) cascade.checked = false;
      var form = modal.querySelector("form");
      if (form) { form.classList.remove("was-validated"); applyDependency(form); }
    });
  });

  /* ---------- Bootstrap client-side validation ---------- */
  document.querySelectorAll("form.needs-validation").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!form.checkValidity()) { event.preventDefault(); event.stopPropagation(); }
      form.classList.add("was-validated");
    });
  });

  /* ---------- Prevent double submits ---------- */
  document.querySelectorAll('form[method="post"]').forEach(function (form) {
    form.addEventListener("submit", function () {
      if (form.classList.contains("needs-validation") && !form.checkValidity()) return;
      setTimeout(function () {
        form.querySelectorAll("button:not([type=button])").forEach(function (b) { b.disabled = true; });
      }, 0);
    });
  });

  /* ---------- Login page: show password + demo quick-fill ---------- */
  var toggle = document.getElementById("togglePassword");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var pw = document.getElementById("password");
      var show = pw.type === "password";
      pw.type = show ? "text" : "password";
      toggle.innerHTML = show ? '<i class="bi bi-eye-slash"></i>' : '<i class="bi bi-eye"></i>';
    });
  }
  document.querySelectorAll(".js-demo-fill").forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.getElementById("email").value = btn.dataset.email;
      document.getElementById("password").value = btn.dataset.password;
      document.getElementById("password").focus();
    });
  });

  /* ---------- Auto-dismiss success/info alerts ---------- */
  setTimeout(function () {
    document.querySelectorAll(".flash-stack .alert-success, .flash-stack .alert-info").forEach(function (el) {
      if (window.bootstrap) bootstrap.Alert.getOrCreateInstance(el).close();
    });
  }, 6000);
})();

