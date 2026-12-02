-- MySQL dump 10.13  Distrib 8.0.46, for Win64 (x86_64)
--
-- Host: localhost    Database: universitydb
-- ------------------------------------------------------
-- Server version	8.0.46

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `attendance`
--

DROP TABLE IF EXISTS `attendance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance` (
  `AttendanceID` int NOT NULL AUTO_INCREMENT,
  `StudentID` int DEFAULT NULL,
  `CourseID` int DEFAULT NULL,
  `AttendanceDate` date DEFAULT NULL,
  `Status` varchar(20) DEFAULT NULL,
  PRIMARY KEY (`AttendanceID`),
  KEY `StudentID` (`StudentID`),
  KEY `CourseID` (`CourseID`),
  CONSTRAINT `attendance_ibfk_1` FOREIGN KEY (`StudentID`) REFERENCES `student` (`StudentID`),
  CONSTRAINT `attendance_ibfk_2` FOREIGN KEY (`CourseID`) REFERENCES `course` (`CourseID`)
) ENGINE=InnoDB AUTO_INCREMENT=31 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `attendance`
--

LOCK TABLES `attendance` WRITE;
/*!40000 ALTER TABLE `attendance` DISABLE KEYS */;
INSERT INTO `attendance` VALUES (1,4441594,101,'2026-09-06','Present'),(2,4442465,102,'2026-09-06','Present'),(3,4443184,103,'2026-09-07','Present'),(4,4443901,104,'2026-09-07','Absent'),(5,4445928,105,'2026-09-08','Present'),(6,4446832,106,'2026-09-08','Present'),(7,4449275,107,'2026-09-09','Late'),(8,4449462,108,'2026-09-09','Present'),(9,4450372,109,'2026-09-10','Present'),(10,4451048,110,'2026-09-10','Present'),(11,4451850,101,'2026-09-06','Present'),(12,4454119,102,'2026-09-06','Absent'),(13,4456028,103,'2026-09-07','Present'),(14,4457356,104,'2026-09-07','Present'),(15,4458291,105,'2026-09-08','Present'),(16,4460812,106,'2026-09-08','Late'),(17,4462905,107,'2026-09-09','Present'),(18,4463718,108,'2026-09-09','Present'),(19,4463912,109,'2026-09-10','Absent'),(20,4465683,110,'2026-09-10','Present'),(21,4467326,101,'2026-09-06','Present'),(22,4468493,102,'2026-09-06','Present'),(23,4470547,103,'2026-09-07','Late'),(24,4471469,104,'2026-09-07','Present'),(25,4472137,105,'2026-09-08','Present'),(26,4475091,106,'2026-09-08','Absent'),(27,4477381,107,'2026-09-09','Present'),(28,4478231,108,'2026-09-09','Present'),(29,4478245,109,'2026-09-10','Present'),(30,4479104,110,'2026-09-10','Present');
/*!40000 ALTER TABLE `attendance` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `building`
--

DROP TABLE IF EXISTS `building`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `building` (
  `BuildingID` int NOT NULL,
  `BuildingName` varchar(100) DEFAULT NULL,
  `Location` varchar(100) DEFAULT NULL,
  PRIMARY KEY (`BuildingID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `building`
--

LOCK TABLES `building` WRITE;
/*!40000 ALTER TABLE `building` DISABLE KEYS */;
INSERT INTO `building` VALUES (1,'Computer Science Building','Main Campus - Building A'),(2,'Engineering Building','Main Campus - Building B'),(3,'Administration Building','Main Campus - Building C');
/*!40000 ALTER TABLE `building` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `class`
--

DROP TABLE IF EXISTS `class`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `class` (
  `ClassID` int NOT NULL,
  `RoomNumber` varchar(20) DEFAULT NULL,
  `Capacity` int DEFAULT NULL,
  `BuildingID` int DEFAULT NULL,
  PRIMARY KEY (`ClassID`),
  KEY `BuildingID` (`BuildingID`),
  CONSTRAINT `class_ibfk_1` FOREIGN KEY (`BuildingID`) REFERENCES `building` (`BuildingID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `class`
--

LOCK TABLES `class` WRITE;
/*!40000 ALTER TABLE `class` DISABLE KEYS */;
INSERT INTO `class` VALUES (1,'A101',30,1),(2,'A102',35,1),(3,'A201',40,1),(4,'B101',30,2),(5,'B102',35,2),(6,'B201',40,2),(7,'C101',25,3),(8,'C102',30,3);
/*!40000 ALTER TABLE `class` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `club`
--

DROP TABLE IF EXISTS `club`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `club` (
  `ClubID` int NOT NULL,
  `ClubName` varchar(100) DEFAULT NULL,
  `Description` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`ClubID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `club`
--

LOCK TABLES `club` WRITE;
/*!40000 ALTER TABLE `club` DISABLE KEYS */;
INSERT INTO `club` VALUES (1,'Programming Club','Coding club'),(2,'AI Club','Artificial intelligence and machine learning activities'),(3,'Cybersecurity Club','Security workshops and practical challenges'),(4,'Robotics Club','Robotics projects and competitions'),(5,'Technology Club','Technology events and student projects');
/*!40000 ALTER TABLE `club` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `course`
--

DROP TABLE IF EXISTS `course`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `course` (
  `CourseID` int NOT NULL,
  `CourseName` varchar(100) DEFAULT NULL,
  `CreditHours` int DEFAULT NULL,
  `DepartmentID` int DEFAULT NULL,
  `InstructorID` int DEFAULT NULL,
  PRIMARY KEY (`CourseID`),
  KEY `DepartmentID` (`DepartmentID`),
  KEY `InstructorID` (`InstructorID`),
  CONSTRAINT `course_ibfk_1` FOREIGN KEY (`DepartmentID`) REFERENCES `department` (`DepartmentID`),
  CONSTRAINT `course_ibfk_2` FOREIGN KEY (`InstructorID`) REFERENCES `instructor` (`InstructorID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `course`
--

LOCK TABLES `course` WRITE;
/*!40000 ALTER TABLE `course` DISABLE KEYS */;
INSERT INTO `course` VALUES (101,'Introduction to Programming',3,1,1),(102,'Database Systems',3,2,2),(103,'Data Structures',3,1,3),(104,'Software Engineering',3,3,4),(105,'Network Security',3,4,5),(106,'Artificial Intelligence',3,5,6),(107,'Web Development',3,3,1),(108,'Computer Networks',3,4,2),(109,'Systems Analysis',3,2,3),(110,'Machine Learning',3,5,6);
/*!40000 ALTER TABLE `course` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `courseplan`
--

DROP TABLE IF EXISTS `courseplan`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `courseplan` (
  `PlanID` int NOT NULL,
  `DepartmentID` int DEFAULT NULL,
  `PlanName` varchar(100) DEFAULT NULL,
  `Description` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`PlanID`),
  KEY `DepartmentID` (`DepartmentID`),
  CONSTRAINT `courseplan_ibfk_1` FOREIGN KEY (`DepartmentID`) REFERENCES `department` (`DepartmentID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `courseplan`
--

LOCK TABLES `courseplan` WRITE;
/*!40000 ALTER TABLE `courseplan` DISABLE KEYS */;
INSERT INTO `courseplan` VALUES (1,1,'Computer Science Study Plan','Core computer science courses'),(2,2,'Information Systems Study Plan','Core information systems courses'),(3,3,'Software Engineering Study Plan','Core software engineering courses'),(4,4,'Cyber Security Study Plan','Core cybersecurity courses'),(5,5,'Artificial Intelligence Study Plan','Core artificial intelligence courses');
/*!40000 ALTER TABLE `courseplan` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `courseplancourse`
--

DROP TABLE IF EXISTS `courseplancourse`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `courseplancourse` (
  `PlanID` int NOT NULL,
  `CourseID` int NOT NULL,
  `RecommendedSemester` int DEFAULT NULL,
  `IsRequired` tinyint DEFAULT NULL,
  PRIMARY KEY (`PlanID`,`CourseID`),
  KEY `CourseID` (`CourseID`),
  CONSTRAINT `courseplancourse_ibfk_1` FOREIGN KEY (`PlanID`) REFERENCES `courseplan` (`PlanID`),
  CONSTRAINT `courseplancourse_ibfk_2` FOREIGN KEY (`CourseID`) REFERENCES `course` (`CourseID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `courseplancourse`
--

LOCK TABLES `courseplancourse` WRITE;
/*!40000 ALTER TABLE `courseplancourse` DISABLE KEYS */;
INSERT INTO `courseplancourse` VALUES (1,101,1,1),(1,103,2,1),(1,108,3,1),(2,102,1,1),(2,107,3,0),(2,109,2,1),(3,103,3,1),(3,104,2,1),(3,107,1,1),(4,102,3,0),(4,105,2,1),(4,108,1,1),(5,101,1,1),(5,106,2,1),(5,110,3,1);
/*!40000 ALTER TABLE `courseplancourse` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `department`
--

DROP TABLE IF EXISTS `department`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `department` (
  `DepartmentID` int NOT NULL,
  `DepartmentName` varchar(100) NOT NULL,
  `HeadInstructorID` int DEFAULT NULL,
  PRIMARY KEY (`DepartmentID`),
  UNIQUE KEY `HeadInstructorID` (`HeadInstructorID`),
  CONSTRAINT `fk_department_head_instructor` FOREIGN KEY (`HeadInstructorID`) REFERENCES `instructor` (`InstructorID`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `department`
--

LOCK TABLES `department` WRITE;
/*!40000 ALTER TABLE `department` DISABLE KEYS */;
INSERT INTO `department` VALUES (1,'Computer Science',NULL),(2,'Information Systems',NULL),(3,'Software Engineering',NULL),(4,'Cyber Security',NULL),(5,'Artificial Intelligence',NULL);
/*!40000 ALTER TABLE `department` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `enrollment`
--

DROP TABLE IF EXISTS `enrollment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `enrollment` (
  `EnrollmentID` int NOT NULL AUTO_INCREMENT,
  `StudentID` int NOT NULL,
  `CourseID` int NOT NULL,
  `SemesterID` int NOT NULL,
  `EnrollmentDate` date DEFAULT NULL,
  `Status` varchar(20) DEFAULT NULL,
  PRIMARY KEY (`EnrollmentID`),
  UNIQUE KEY `Enrollment_index_0` (`StudentID`,`CourseID`,`SemesterID`),
  KEY `CourseID` (`CourseID`),
  KEY `SemesterID` (`SemesterID`),
  CONSTRAINT `enrollment_ibfk_1` FOREIGN KEY (`StudentID`) REFERENCES `student` (`StudentID`),
  CONSTRAINT `enrollment_ibfk_2` FOREIGN KEY (`CourseID`) REFERENCES `course` (`CourseID`),
  CONSTRAINT `enrollment_ibfk_3` FOREIGN KEY (`SemesterID`) REFERENCES `semester` (`SemesterID`)
) ENGINE=InnoDB AUTO_INCREMENT=31 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `enrollment`
--

LOCK TABLES `enrollment` WRITE;
/*!40000 ALTER TABLE `enrollment` DISABLE KEYS */;
INSERT INTO `enrollment` VALUES (1,4441594,101,1,'2026-08-24','Enrolled'),(2,4442465,102,1,'2026-08-24','Enrolled'),(3,4443184,103,1,'2026-08-24','Enrolled'),(4,4443901,104,1,'2026-08-24','Enrolled'),(5,4445928,105,1,'2026-08-24','Enrolled'),(6,4446832,106,1,'2026-08-24','Enrolled'),(7,4449275,107,1,'2026-08-24','Enrolled'),(8,4449462,108,1,'2026-08-24','Enrolled'),(9,4450372,109,1,'2026-08-24','Enrolled'),(10,4451048,110,1,'2026-08-24','Enrolled'),(11,4451850,101,1,'2026-08-25','Enrolled'),(12,4454119,102,1,'2026-08-25','Enrolled'),(13,4456028,103,1,'2026-08-25','Enrolled'),(14,4457356,104,1,'2026-08-25','Enrolled'),(15,4458291,105,1,'2026-08-25','Enrolled'),(16,4460812,106,1,'2026-08-25','Enrolled'),(17,4462905,107,1,'2026-08-25','Enrolled'),(18,4463718,108,1,'2026-08-25','Enrolled'),(19,4463912,109,1,'2026-08-25','Enrolled'),(20,4465683,110,1,'2026-08-25','Enrolled'),(21,4467326,101,1,'2026-08-26','Enrolled'),(22,4468493,102,1,'2026-08-26','Enrolled'),(23,4470547,103,1,'2026-08-26','Enrolled'),(24,4471469,104,1,'2026-08-26','Enrolled'),(25,4472137,105,1,'2026-08-26','Enrolled'),(26,4475091,106,1,'2026-08-26','Enrolled'),(27,4477381,107,1,'2026-08-26','Enrolled'),(28,4478231,108,1,'2026-08-26','Enrolled'),(29,4478245,109,1,'2026-08-26','Enrolled'),(30,4479104,110,1,'2026-08-26','Enrolled');
/*!40000 ALTER TABLE `enrollment` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `exam`
--

DROP TABLE IF EXISTS `exam`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `exam` (
  `ExamID` int NOT NULL,
  `CourseID` int DEFAULT NULL,
  `ExamDate` date DEFAULT NULL,
  `ExamType` varchar(30) DEFAULT NULL,
  `TotalMarks` int DEFAULT NULL,
  PRIMARY KEY (`ExamID`),
  KEY `CourseID` (`CourseID`),
  CONSTRAINT `exam_ibfk_1` FOREIGN KEY (`CourseID`) REFERENCES `course` (`CourseID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `exam`
--

LOCK TABLES `exam` WRITE;
/*!40000 ALTER TABLE `exam` DISABLE KEYS */;
INSERT INTO `exam` VALUES (201,101,'2026-10-18','Midterm',30),(202,102,'2026-10-19','Midterm',30),(203,103,'2026-10-20','Midterm',30),(204,104,'2026-10-21','Midterm',30),(205,105,'2026-10-22','Midterm',30),(206,106,'2026-10-25','Midterm',30),(207,107,'2026-10-26','Midterm',30),(208,108,'2026-10-27','Midterm',30),(209,109,'2026-10-28','Midterm',30),(210,110,'2026-10-29','Midterm',30);
/*!40000 ALTER TABLE `exam` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `grade`
--

DROP TABLE IF EXISTS `grade`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `grade` (
  `GradeID` int NOT NULL AUTO_INCREMENT,
  `StudentID` int NOT NULL,
  `ExamID` int NOT NULL,
  `Score` decimal(5,2) DEFAULT NULL,
  PRIMARY KEY (`GradeID`),
  UNIQUE KEY `Grade_index_1` (`StudentID`,`ExamID`),
  KEY `ExamID` (`ExamID`),
  CONSTRAINT `grade_ibfk_1` FOREIGN KEY (`StudentID`) REFERENCES `student` (`StudentID`),
  CONSTRAINT `grade_ibfk_2` FOREIGN KEY (`ExamID`) REFERENCES `exam` (`ExamID`)
) ENGINE=InnoDB AUTO_INCREMENT=16 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `grade`
--

LOCK TABLES `grade` WRITE;
/*!40000 ALTER TABLE `grade` DISABLE KEYS */;
INSERT INTO `grade` VALUES (1,4441594,201,92.50),(2,4442465,201,85.00),(3,4443184,201,88.75),(4,4443901,201,79.00),(5,4445928,201,95.00),(6,4446832,201,84.50),(7,4449275,201,89.00),(8,4449462,201,76.25),(9,4450372,201,87.50),(10,4451048,201,83.00),(11,4451850,201,81.50),(12,4454119,201,91.00);
/*!40000 ALTER TABLE `grade` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `instructor`
--

DROP TABLE IF EXISTS `instructor`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `instructor` (
  `InstructorID` int NOT NULL,
  `Name` varchar(100) NOT NULL,
  `Email` varchar(100) DEFAULT NULL,
  `DepartmentID` int DEFAULT NULL,
  `UserID` int DEFAULT NULL,
  PRIMARY KEY (`InstructorID`),
  UNIQUE KEY `Email` (`Email`),
  UNIQUE KEY `UserID` (`UserID`),
  KEY `DepartmentID` (`DepartmentID`),
  CONSTRAINT `fk_instructor_user` FOREIGN KEY (`UserID`) REFERENCES `users` (`UserID`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `instructor_ibfk_1` FOREIGN KEY (`DepartmentID`) REFERENCES `department` (`DepartmentID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `instructor`
--

LOCK TABLES `instructor` WRITE;
/*!40000 ALTER TABLE `instructor` DISABLE KEYS */;
INSERT INTO `instructor` VALUES (1,'Murdi Ghurmallah Hasan Al-Zahrani','mgzahrani@uqu.edu.sa',1,31),(2,'Mohammed Juraif Awadh Al-Sulami','mjasulami@uqu.edu.sa',2,32),(3,'Ashraf Mohammed Salih Eid','amsaleid@uqu.edu.sa',3,33),(4,'Turki Ali Hasin Al-Ghamdi','taghamdi@uqu.edu.sa',4,34),(5,'Jumana Mohammed Faraj Al-Wafi','jmalwafi@uqu.edu.sa',5,35),(6,'Raed Nabil Saeed Ghazawi','rnghazawi@uqu.edu.sa',1,36);
/*!40000 ALTER TABLE `instructor` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `schedule`
--

DROP TABLE IF EXISTS `schedule`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `schedule` (
  `ScheduleID` int NOT NULL,
  `CourseID` int DEFAULT NULL,
  `ClassID` int DEFAULT NULL,
  `SemesterID` int DEFAULT NULL,
  `Day` varchar(15) DEFAULT NULL,
  `StartTime` time DEFAULT NULL,
  `EndTime` time DEFAULT NULL,
  PRIMARY KEY (`ScheduleID`),
  KEY `CourseID` (`CourseID`),
  KEY `ClassID` (`ClassID`),
  KEY `SemesterID` (`SemesterID`),
  CONSTRAINT `schedule_ibfk_1` FOREIGN KEY (`CourseID`) REFERENCES `course` (`CourseID`),
  CONSTRAINT `schedule_ibfk_2` FOREIGN KEY (`ClassID`) REFERENCES `class` (`ClassID`),
  CONSTRAINT `schedule_ibfk_3` FOREIGN KEY (`SemesterID`) REFERENCES `semester` (`SemesterID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `schedule`
--

LOCK TABLES `schedule` WRITE;
/*!40000 ALTER TABLE `schedule` DISABLE KEYS */;
INSERT INTO `schedule` VALUES (1,101,1,1,'Sunday','08:00:00','09:30:00'),(2,102,2,1,'Sunday','10:00:00','11:30:00'),(3,103,3,1,'Monday','08:00:00','09:30:00'),(4,104,4,1,'Monday','10:00:00','11:30:00'),(5,105,5,1,'Tuesday','08:00:00','09:30:00'),(6,106,6,1,'Tuesday','10:00:00','11:30:00'),(7,107,7,1,'Wednesday','08:00:00','09:30:00'),(8,108,8,1,'Wednesday','10:00:00','11:30:00'),(9,109,1,2,'Thursday','08:00:00','09:30:00'),(10,110,2,2,'Thursday','10:00:00','11:30:00');
/*!40000 ALTER TABLE `schedule` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `semester`
--

DROP TABLE IF EXISTS `semester`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `semester` (
  `SemesterID` int NOT NULL,
  `SemesterName` varchar(50) DEFAULT NULL,
  `StartDate` date DEFAULT NULL,
  `EndDate` date DEFAULT NULL,
  PRIMARY KEY (`SemesterID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `semester`
--

LOCK TABLES `semester` WRITE;
/*!40000 ALTER TABLE `semester` DISABLE KEYS */;
INSERT INTO `semester` VALUES (1,'First Semester 2026','2026-08-23','2026-12-17'),(2,'Second Semester 2027','2027-01-10','2027-05-20');
/*!40000 ALTER TABLE `semester` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `student`
--

DROP TABLE IF EXISTS `student`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `student` (
  `StudentID` int NOT NULL,
  `Name` varchar(100) NOT NULL,
  `Email` varchar(100) DEFAULT NULL,
  `DepartmentID` int DEFAULT NULL,
  `ClubID` int DEFAULT NULL,
  `UserID` int DEFAULT NULL,
  PRIMARY KEY (`StudentID`),
  UNIQUE KEY `Email` (`Email`),
  UNIQUE KEY `UserID` (`UserID`),
  KEY `DepartmentID` (`DepartmentID`),
  KEY `ClubID` (`ClubID`),
  CONSTRAINT `fk_student_user` FOREIGN KEY (`UserID`) REFERENCES `users` (`UserID`) ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT `student_ibfk_1` FOREIGN KEY (`DepartmentID`) REFERENCES `department` (`DepartmentID`),
  CONSTRAINT `student_ibfk_2` FOREIGN KEY (`ClubID`) REFERENCES `club` (`ClubID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `student`
--

LOCK TABLES `student` WRITE;
/*!40000 ALTER TABLE `student` DISABLE KEYS */;
INSERT INTO `student` VALUES (4441594,'Raad Saud Al-Omairi','s4441594@uqu.edu.sa',3,1,13),(4442465,'Munther Abdulrahman Al-Hudhali','s4442465@uqu.edu.sa',4,1,21),(4443184,'Azzam Thabit Al-Luqmani','s4443184@uqu.edu.sa',1,1,5),(4443901,'Mohammed Eid Al-Otaibi','s4443901@uqu.edu.sa',5,2,29),(4445928,'Mohammed Adnan Al-Sulimani','s4445928@uqu.edu.sa',5,2,25),(4446832,'Faisal Salih Al-Qurashi','s4446832@uqu.edu.sa',3,2,17),(4449275,'Yazeed Turki Al-Sharif','s4449275@uqu.edu.sa',1,3,4),(4449462,'Abdulsamad Khalid Khan','s4449462@uqu.edu.sa',2,3,9),(4450372,'Mohammed Abdulmonem Al-Harbi','s4450372@uqu.edu.sa',4,3,24),(4451048,'Abdulrahman Ahmed Sumait','s4451048@uqu.edu.sa',1,4,3),(4451850,'Abdullah Hasan Al-Asmari','s4451850@uqu.edu.sa',2,4,8),(4454119,'Hatim Salih Al-Khedhidi','s4454119@uqu.edu.sa',3,4,16),(4456028,'Abdulhadi Saad Al-Otaibi','s4456028@uqu.edu.sa',2,NULL,12),(4457356,'Attiah Awadh Al-Thaqafi','s4457356@uqu.edu.sa',5,NULL,28),(4458291,'Abdulkarim Abdulrahman Al-Rubaian','s4458291@uqu.edu.sa',4,NULL,20),(4460812,'Muhannad Omar Al-Sharif','s4460812@uqu.edu.sa',5,NULL,27),(4462905,'Nawaf Shakir Al-Omairi','s4462905@uqu.edu.sa',3,NULL,15),(4463718,'Nader Talal Al-Mutrafi','s4463718@uqu.edu.sa',4,NULL,19),(4463912,'Osama Ahmed Al-Khairi','s4463912@uqu.edu.sa',1,NULL,2),(4465683,'Muhalhal Abdullah Al-Zahrani','s4465683@uqu.edu.sa',4,NULL,23),(4467326,'Khalid Hatim Al-Zahrani','s4467326@uqu.edu.sa',2,NULL,7),(4468493,'Ghassan Sami Al-Hazmi','s4468493@uqu.edu.sa',2,NULL,11),(4470547,'Ammar Salah Badri','s4470547@uqu.edu.sa',3,NULL,18),(4471469,'Abdulrahman Ali Al-Zahrani','s4471469@uqu.edu.sa',5,NULL,26),(4472137,'Abdullah Redah Al-Maliki','s4472137@uqu.edu.sa',2,NULL,10),(4475091,'Moayad Jalal Ashi','s4475091@uqu.edu.sa',1,NULL,6),(4477381,'Amer Saeed Al-Qahtani','s4477381@uqu.edu.sa',3,NULL,14),(4478231,'Nawaf Ahmed Al-Zahrani','s4478231@uqu.edu.sa',1,NULL,1),(4478245,'Hattan Eid Al-Sulami','s4478245@uqu.edu.sa',5,NULL,30),(4479104,'Fahad Abdullah Al-Mutrafi','s4479104@uqu.edu.sa',4,NULL,22);
/*!40000 ALTER TABLE `student` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `UserID` int NOT NULL AUTO_INCREMENT,
  `Email` varchar(100) NOT NULL,
  `Password` varchar(255) NOT NULL,
  `Role` varchar(20) NOT NULL,
  PRIMARY KEY (`UserID`),
  UNIQUE KEY `Email` (`Email`)
) ENGINE=InnoDB AUTO_INCREMENT=38 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES (1,'s4478231@uqu.edu.sa','pbkdf2:sha256:600000$8014c5ff88bf5849f330935341ba4bfc$2522ab053ec84d3b500303ee79578ad136458c47c2dab0de523d08b8fc465928','Student'),(2,'s4463912@uqu.edu.sa','pbkdf2:sha256:600000$9cda1f43d7001f005f848b088985ac76$5b9bc6428c2ef35262a188fc16077d8f236d40775076b2af3cc0ac5ac5c10b7a','Student'),(3,'s4451048@uqu.edu.sa','pbkdf2:sha256:600000$0b01f7b69dc92eb84a0902aa7e8a81e6$16770e7c9320004a628d45f091c14b0f90f8c1dcb19b05ed51a3f7c19e309162','Student'),(4,'s4449275@uqu.edu.sa','pbkdf2:sha256:600000$1c236dd1d90bf1227aea39c7fd373590$b24d094ae962500b6d07c3dee8bcf84badbd7252b24e6568ddf84ab3fdbfb4f9','Student'),(5,'s4443184@uqu.edu.sa','pbkdf2:sha256:600000$9407bb72f7c2516fd4fc8c4b536097a9$e97fae81f81f54ef98a6c398402486e5de8f3287b28a370a300e37a3022f1f02','Student'),(6,'s4475091@uqu.edu.sa','pbkdf2:sha256:600000$7b4a5d4acc47e367c6978ebb9c0bb076$9ff9989b6d02c4ea4ce4c0ba6caa8934ea978afe8acdfcebf58de61a1c5903de','Student'),(7,'s4467326@uqu.edu.sa','pbkdf2:sha256:600000$40f4dfdced61682fd8ebdff96c3f6dc1$831243ee17e516fa397816d89a4c9ae5bcc17b55fa02e01e1ee93308f083541d','Student'),(8,'s4451850@uqu.edu.sa','pbkdf2:sha256:600000$ad251558e4d49b7acb792f4e86ef6e4d$66714e1501f2ac98e4d99f50ea17bdecfc16195cd746fea713f9fe0767ba4905','Student'),(9,'s4449462@uqu.edu.sa','pbkdf2:sha256:600000$96dc9450e3319d92ad98a74bae0129e7$c93ab0adbcd49bc075647fa238547546e9369aaf5b02129bd6fc5f78ea6ba58f','Student'),(10,'s4472137@uqu.edu.sa','pbkdf2:sha256:600000$d1e18457bef0828818e5aeab7b84e055$3dc68b43cf47a1ad0395069999ae5e80504c7a4ca3160dec77ecdb38ee60cadc','Student'),(11,'s4468493@uqu.edu.sa','pbkdf2:sha256:600000$2662334f133bc618012fa08d2a46d181$2380c7eb64d7470f95376ceb9d4b5da60fe9b3f95dd8f0e418e5052f6f2a40c5','Student'),(12,'s4456028@uqu.edu.sa','pbkdf2:sha256:600000$7cb6191b29b3c4c644df4ca2c423d4be$956d9b3f17a328dd58ac572ff4f12a86cb41d3917943b3887a92f23480d04198','Student'),(13,'s4441594@uqu.edu.sa','pbkdf2:sha256:600000$a106b7dfec788f8099042cffa98dc28b$803210ccad8ae9373e64315f3c1429f2f891001cfcdaead39b4b053e0fa8414e','Student'),(14,'s4477381@uqu.edu.sa','pbkdf2:sha256:600000$eb35d8d3bcb136171d7349bc8d6632b1$6cc79e615e73e995c74b3b6dc7c421dd696b851173288fae5f4c99b5734e0e1b','Student'),(15,'s4462905@uqu.edu.sa','pbkdf2:sha256:600000$8db5368221c5e7efc394efbf94d54b00$89d1f66ee8cc70ba37dad1f20afe248bc4607ce364d2e5e9d408fa91111028c3','Student'),(16,'s4454119@uqu.edu.sa','pbkdf2:sha256:600000$d286e5eca6d177e04a3514160c9e93e9$dac2395e8e2f492ac31f7ec512d557ebfd2be0026f6e428debeff164ba7be53c','Student'),(17,'s4446832@uqu.edu.sa','pbkdf2:sha256:600000$33abc136aec13cbc6e2802320df60c5e$77d8f1e2e8f013aa19cfa5cc88b5d912a68808ed03aec6c2af8bbe7bdade0bed','Student'),(18,'s4470547@uqu.edu.sa','pbkdf2:sha256:600000$89f9f90eecc545e6c9bf5554f14f7d99$38b3014ef2be8a5b84b7afb9c8430e69348a19d63bfd024647f36c23d9e87a6a','Student'),(19,'s4463718@uqu.edu.sa','pbkdf2:sha256:600000$7fb687a5e26c63e310795e558924d84b$d14be07143b8c7b79f1e2cf736048be2fe5a68da7fac682342fe6be7958023a5','Student'),(20,'s4458291@uqu.edu.sa','pbkdf2:sha256:600000$103f0fd1aba8960b041754c23ab5f765$64d292f76689273177eca1e4ee117117eb49bf2041f106a8aabc807e77325da4','Student'),(21,'s4442465@uqu.edu.sa','pbkdf2:sha256:600000$28c9b0debde6d65e4be7a4ca24d649de$926d93754cb75e8c85b1a5d36c50728c2efa358c11fcb94cd55c7a43c50f58e2','Student'),(22,'s4479104@uqu.edu.sa','pbkdf2:sha256:600000$d1ffc96627dc46f2c0828f6962235a31$ecd084f2dfe85de8dd2f2c8b5ae1b50525d15045fe06dbc19f44f952faa23c7a','Student'),(23,'s4465683@uqu.edu.sa','pbkdf2:sha256:600000$1de7b918012d626cf4b69cc5e95f81b2$35ce851591877b6f8f69d50bb39401702ade93068b2db203d9ce823ba7a849a0','Student'),(24,'s4450372@uqu.edu.sa','pbkdf2:sha256:600000$490f4e4b1a0b906e4cb64e2f435597ff$64c9b45a93588a97d4131e306f5c1fae14d28c6c554f4f29b00c2461a6297317','Student'),(25,'s4445928@uqu.edu.sa','pbkdf2:sha256:600000$43fe221d2cbbf79535a7544fcd28a998$7bfd8d9eac1f35df5205bc1e1722d56b7f5555368b046adcbf9e0158222c9848','Student'),(26,'s4471469@uqu.edu.sa','pbkdf2:sha256:600000$5f174c4ba58fb127498e68d6c89e32d1$8800b1eefb6ed585e5f935d93909f2f63ccd528d7cf37b20a1295b9aeacfb436','Student'),(27,'s4460812@uqu.edu.sa','pbkdf2:sha256:600000$e2acd8f02023163367aca38c69dcaac6$a018e08b08ad8191b7cf5a9cf9f40c970c11cfc2ed825bdb5a1d6ae05cb3bc3f','Student'),(28,'s4457356@uqu.edu.sa','pbkdf2:sha256:600000$c66083d02880bbfb55ef098e5f1ace7b$c5a81cf33c7a6f6be2a5dea3d0298de833e590e61eb8aa7f92c443929d7b3b59','Student'),(29,'s4443901@uqu.edu.sa','pbkdf2:sha256:600000$164e2062c551716b7831c1dfe75c5646$8f3289a9611f243b1922ab62b8c56c2ddaedab8e7ea970c427f64c41c7f854ec','Student'),(30,'s4478245@uqu.edu.sa','pbkdf2:sha256:600000$91ab71130cd01f8286afa3886e8d073c$9ede7dcc18af2b08bdd34fe974b208d448caa422d1b09722a9abab8c1573192d','Student'),(31,'mgzahrani@uqu.edu.sa','pbkdf2:sha256:600000$2d2910f37dd406e903660dbab7dcf21b$8171f4aafb6fddedfdbd69d91c06df64ce2ddc974ac24628a1a6ca14af3b164b','Instructor'),(32,'mjasulami@uqu.edu.sa','pbkdf2:sha256:600000$228e0e70b6692ecf4ef987ccfbc0367f$bde1b81c55f81247256ce62b2d07e43cb9d21d6d86fddd2d1b58c70967bc7f6a','Instructor'),(33,'amsaleid@uqu.edu.sa','pbkdf2:sha256:600000$f29826b8cb6bcddb4b40c3b18facc652$893673eade3c525a3e3165121c1ca13efa0385707988e9799ef89be57e5bffd4','Instructor'),(34,'taghamdi@uqu.edu.sa','pbkdf2:sha256:600000$5b7682fb1f55c249a8ece5ff1829cf59$ef828cf3eaa7f54dc23e0730fb0a373349744b22dc700f4aa2c4f738ed4b2c78','Instructor'),(35,'jmalwafi@uqu.edu.sa','pbkdf2:sha256:600000$85164d4838fe262baaa57639f644c2e3$4d0c7854bf6ef06c84658995760c2b62825f87acd86349a3770f4e40f6d31390','Instructor'),(36,'rnghazawi@uqu.edu.sa','pbkdf2:sha256:600000$1bd91bb05c41729b29a343f75ef8e594$e95ee974652f5ca02ef6ac9e71ab4700130d15cba2df724d1b8cbcb80fe0c2f3','Instructor'),(37,'admin@university.edu','pbkdf2:sha256:600000$7f7d28823a3be5cf2b7501ca5f771f59$dcb14ab19daa420e6b9b8146072290020163f66fbd3ddce1833aaca0dca79d28','Admin');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'universitydb'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-11-30 12:14:48
