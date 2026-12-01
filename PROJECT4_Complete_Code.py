# PROJECT4: Student Academic Management System
# Single-file version: models, CSV storage, and console application.

from abc import ABC, abstractmethod
import csv
import json
from pathlib import Path

class Reportable(ABC):
    @abstractmethod
    def generate_report(self) -> str:
        raise NotImplementedError


class AcademicRecord(Reportable, ABC):
    def __init__(self, prn, name, department, semester):
        self._prn, self._name = prn.strip(), name.strip()
        self._department = department.strip()
        self._semester = int(semester)
        if not self._prn or not self._name or self._semester < 1:
            raise ValueError("Valid PRN, name and semester required")

    @property
    def prn(self):
        return self._prn

    @property
    def name(self):
        return self._name

    @abstractmethod
    def calculate_average(self):
        ...


class Subject:
    def __init__(self, code, name, marks=None):
        self.code, self.name = code.strip(), name.strip()
        self.marks = []
        for mark in marks or []:
            self.add_mark(mark)

    def add_mark(self, mark):
        mark = float(mark)
        if not 0 <= mark <= 100:
            raise ValueError("Marks must be between 0 and 100")
        self.marks.append(mark)

    def average(self):
        return sum(self.marks) / len(self.marks) if self.marks else None


class Attendance:
    def __init__(self, present=0, total=0):
        self.present, self.total = int(present), int(total)
        if self.present < 0 or self.total < self.present:
            raise ValueError("Invalid attendance counters")

    def record(self, is_present):
        self.total += 1
        if is_present:
            self.present += 1

    def percentage(self):
        return 100 * self.present / self.total if self.total else 0.0


class Student(AcademicRecord):
    def __init__(self, prn, name, department, semester):
        super().__init__(prn, name, department, semester)
        self.subjects = {}
        self.attendance = Attendance()

    def add_subject(self, subject):
        if subject.code in self.subjects:
            raise ValueError("Subject code already exists")
        self.subjects[subject.code] = subject

    def calculate_average(self):
        marks = [m for s in self.subjects.values() for m in s.marks]
        return sum(marks) / len(marks) if marks else None

    def grade(self):
        x = self.calculate_average()
        if x is None:
            return "N/A"
        return ("A" if x >= 80 else "B" if x >= 70 else
                "C" if x >= 60 else "D" if x >= 40 else "F")

    def generate_report(self):
        avg = self.calculate_average()
        avg_text = f"{avg:.2f}" if avg is not None else "N/A"
        lines = [f"Student: {self.name} ({self.prn})",
                 f"Department: {self._department} | Semester: {self._semester}",
                 f"Average: {avg_text} | Grade: {self.grade()}",
                 f"Attendance: {self.attendance.percentage():.1f}%"]
        for s in self.subjects.values():
            lines.append(f"{s.code} {s.name}: {s.marks}")
        return "\n".join(lines)

class StorageError(Exception):
    pass


class RecordStorage(ABC):
    @abstractmethod
    def load_all(self):
        ...

    @abstractmethod
    def save_all(self, students):
        ...


class CSVStorage(RecordStorage):
    FIELDS = ["prn", "name", "department", "semester",
              "present", "total", "subjects_json"]

    def __init__(self, path="data/students.csv"):
        self.path = Path(path)

    def load_all(self):
        if not self.path.exists():
            return []
        try:
            with self.path.open(newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            result = []
            for r in rows:
                s = Student(r["prn"], r["name"], r["department"], int(r["semester"]))
                s.attendance = Attendance(int(r["present"]), int(r["total"]))
                for x in json.loads(r["subjects_json"] or "[]"):
                    s.add_subject(Subject(x["code"], x["name"], x["marks"]))
                result.append(s)
            return result
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StorageError(f"Could not load {self.path}: {exc}") from exc

    def save_all(self, students):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=self.FIELDS)
                w.writeheader()
                for s in students:
                    items = [{"code": x.code, "name": x.name, "marks": x.marks}
                             for x in s.subjects.values()]
                    w.writerow({"prn": s.prn, "name": s.name,
                                "department": s._department, "semester": s._semester,
                                "present": s.attendance.present,
                                "total": s.attendance.total,
                                "subjects_json": json.dumps(items)})
        except OSError as exc:
            raise StorageError(f"Could not save {self.path}: {exc}") from exc

class AcademicSystem:
    def __init__(self, storage):
        self.storage = storage
        self.students = {s.prn: s for s in storage.load_all()}

    def add_student(self, student):
        if student.prn in self.students:
            raise ValueError("PRN already exists")
        self.students[student.prn] = student
        self.storage.save_all(self.students.values())

    def find_student(self, prn):
        try:
            return self.students[prn.strip()]
        except KeyError as e:
            raise LookupError("Student not found") from e

    def delete_student(self, prn):
        s = self.find_student(prn)
        del self.students[s.prn]
        self.storage.save_all(self.students.values())

    def add_mark(self, prn, subject_code, mark):
        s = self.find_student(prn)
        try:
            subject = s.subjects[subject_code]
        except KeyError as e:
            raise LookupError("Subject not found") from e
        subject.add_mark(mark)
        self.storage.save_all(self.students.values())

    def record_attendance(self, prn, present):
        self.find_student(prn).attendance.record(present)
        self.storage.save_all(self.students.values())

    def report(self, prn):
        return self.find_student(prn).generate_report()


def main():
    system = AcademicSystem(CSVStorage())
    while True:
        print("1 Add  2 Report  3 Attendance  4 Delete  0 Exit")
        choice = input("Choice: ").strip()
        try:
            if choice == "0":
                break
            elif choice == "1":
                s = Student(input("PRN: "), input("Name: "),
                            input("Department: "), input("Semester: "))
                system.add_student(s)
                print("Saved.")
            elif choice == "2":
                print(system.report(input("PRN: ")))
            elif choice == "3":
                prn = input("PRN: ")
                present = input("Present? y/n: ").lower() == "y"
                system.record_attendance(prn, present)
                print("Saved.")
            elif choice == "4":
                system.delete_student(input("PRN: "))
                print("Deleted.")
            else:
                print("Choose a listed option.")
        except (ValueError, LookupError, StorageError) as e:
            print(f"Operation failed: {e}")


if __name__ == "__main__":
    main()

