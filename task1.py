import threading
import time
import random
import os
from datetime import datetime
from typing import List, Dict, Tuple
import math
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing as mp

GOLDEN_RATIO = (1 + math.sqrt(5)) / 2  # Золотое сечение
EXAM_START_TIME = time.time()

class Question:
    """Класс для представления вопроса"""
    def __init__(self, text: str):
        self.text = text
        self.words = text.split()
        self.correct_answers = 0
        self.total_attempts = 0

class Student:
    """Класс для представления студента"""
    def __init__(self, name: str, gender: str):
        self.name = name
        self.gender = gender
        self.status = "Очередь"
        self.exam_start_time = None
        self.exam_end_time = None
        self.examiner = None

class Examiner:
    """Класс для представления экзаменатора"""
    def __init__(self, name: str, gender: str):
        self.name = name
        self.gender = gender
        self.current_student = None
        self.total_students = 0
        self.failed_students = 0
        self.work_time = 0.0
        self.is_on_lunch = False
        self.is_finished = False
        self.lock = threading.Lock()

class ExamSimulation:
    """Основной класс для симуляции экзамена"""
    
    def __init__(self):
        self.examiners: List[Examiner] = []
        self.students: List[Student] = []
        self.questions: List[Question] = []
        self.student_queue = []
        self.completed_students = []
        self.exam_start_time = time.time()
        self.print_lock = threading.Lock()
        
    def load_data(self):
        """Загрузка данных из файлов"""
        try:

            with open('examiners.txt', 'r', encoding='utf-8') as f:
                examiners_data = f.read().strip().split()
                for i in range(0, len(examiners_data), 2):
                    if i + 1 < len(examiners_data):
                        self.examiners.append(Examiner(examiners_data[i], examiners_data[i+1]))
            

            with open('students.txt', 'r', encoding='utf-8') as f:
                students_data = f.read().strip().split()
                for i in range(0, len(students_data), 2):
                    if i + 1 < len(students_data):
                        self.students.append(Student(students_data[i], students_data[i+1]))
            

            with open('questions.txt', 'r', encoding='utf-8') as f:
                questions_data = f.read().strip().split('\n')
                for question_text in questions_data:
                    if question_text.strip():
                        self.questions.append(Question(question_text.strip()))
            
            # Инициализация очереди студентов
            self.student_queue = self.students.copy()
            
        except FileNotFoundError as e:
            print(f"Ошибка загрузки файлов: {e}")
            raise
    
    def calculate_golden_ratio_probabilities(self, word_count: int) -> List[float]:
        """Расчет вероятностей по золотому сечению"""
        probabilities = []
        remaining_prob = 1.0
        
        for i in range(word_count):
            if i == word_count - 1:
                probabilities.append(remaining_prob)
            else:
                prob = remaining_prob / GOLDEN_RATIO
                probabilities.append(prob)
                remaining_prob -= prob
        
        return probabilities
    
    def select_word_by_gender(self, question: Question, gender: str) -> str:
        """Выбор слова из вопроса в зависимости от пола"""
        probabilities = self.calculate_golden_ratio_probabilities(len(question.words))
        
        if gender == 'М':

            return random.choices(question.words, weights=probabilities)[0]
        else:

            reversed_probabilities = probabilities[::-1]
            return random.choices(question.words, weights=reversed_probabilities)[0]
    
    def examiner_selects_answers(self, question: Question) -> List[str]:
        """Экзаменатор выбирает верные ответы"""
        selected_answers = set()
        
        while True:
            random_word = random.choice(question.words)
            selected_answers.add(random_word)
            
            if random.random() > 1/3 or len(selected_answers) == len(question.words):
                break
        
        return list(selected_answers)
    
    def conduct_exam_for_student(self, examiner: Examiner, student: Student) -> bool:
        """Проведение экзамена для одного студента"""
        student.exam_start_time = time.time()
        
        name_length = len(examiner.name)
        exam_duration = random.uniform(name_length - 1, name_length + 1)
        
        correct_answers = 0
        total_questions = min(3, len(self.questions)) 
        
        for i in range(total_questions):
            question = random.choice(self.questions)
            question.total_attempts += 1
            
            student_answer = self.select_word_by_gender(question, student.gender)
            
            correct_answers_list = self.examiner_selects_answers(question)
            
            if student_answer in correct_answers_list:
                correct_answers += 1
                question.correct_answers += 1
        
        time.sleep(exam_duration)
        student.exam_end_time = time.time()
        
        mood = random.random()
        
        if mood < 1/8:  # Плохое настроение
            return False
        elif mood < 1/8 + 1/4:  # Хорошее настроение
            return True
        else:  # Нейтральное настроение
            return correct_answers > (total_questions - correct_answers)
    
    def examiner_process(self, examiner: Examiner):
        """Процесс работы экзаменатора"""
        lunch_taken = False
        
        while True:
            current_time = time.time() - self.exam_start_time
            if not lunch_taken and current_time >= 30:
                with examiner.lock:
                    examiner.is_on_lunch = True
                
                lunch_duration = random.uniform(12, 18)
                time.sleep(lunch_duration)
                
                with examiner.lock:
                    examiner.is_on_lunch = False
                    examiner.work_time += lunch_duration
                lunch_taken = True
            
            with self.print_lock:
                if self.student_queue:
                    student = self.student_queue.pop(0)
                    with examiner.lock:
                        examiner.current_student = student
                        examiner.total_students += 1
                    student.examiner = examiner
                else:
                    with examiner.lock:
                        examiner.current_student = None
                        examiner.is_finished = True
                    break
            
            exam_result = self.conduct_exam_for_student(examiner, student)
            
            with self.print_lock:
                student.status = "Сдал" if exam_result else "Провалил"
                if not exam_result:
                    with examiner.lock:
                        examiner.failed_students += 1
                
                self.completed_students.append(student)
                
                with examiner.lock:
                    if student.exam_start_time and student.exam_end_time:
                        examiner.work_time += (student.exam_end_time - student.exam_start_time)
                    examiner.current_student = None
            
            time.sleep(0.1)
    
    def display_current_status(self):
        """Отображение текущего статуса экзамена"""
        while True:
            os.system('cls' if os.name == 'nt' else 'clear')
            
            with self.print_lock:
                print("+------------+----------+")
                print("| Студент    |  Статус  |")
                print("+------------+----------+")
                
                queue_students = [s for s in self.students if s.status == "Очередь"]
                passed_students = [s for s in self.students if s.status == "Сдал"]
                failed_students = [s for s in self.students if s.status == "Провалил"]
                
                for student in queue_students:
                    print(f"| {student.name:<10} | {student.status:<8} |")
                
                for student in passed_students:
                    print(f"| {student.name:<10} | {student.status:<8} |")
                
                for student in failed_students:
                    print(f"| {student.name:<10} | {student.status:<8} |")
                
                print("+------------+----------+")
                print()
                
                print("+-------------+-----------------+-----------------+---------+--------------+")
                print("| Экзаменатор | Текущий студент | Всего студентов | Завалил | Время работы |")
                print("+-------------+-----------------+-----------------+---------+--------------+")
                
                for examiner in self.examiners:
                    with examiner.lock:
                        current_student = examiner.current_student.name if examiner.current_student else "-"
                        print(f"| {examiner.name:<11} | {current_student:<15} | {examiner.total_students:<15} | {examiner.failed_students:<7} | {examiner.work_time:<10.2f} |")
                
                print("+-------------+-----------------+-----------------+---------+--------------+")
                print()
                
                remaining_count = len([s for s in self.students if s.status == "Очередь"])
                total_count = len(self.students)
                elapsed_time = time.time() - self.exam_start_time
                
                print(f"Осталось в очереди: {remaining_count} из {total_count}")
                print(f"Время с момента начала экзамена: {elapsed_time:.2f}")
                print()
            
            all_finished = all(examiner.is_finished for examiner in self.examiners)
            if all_finished and not self.student_queue:
                break
            
            time.sleep(0.5)
    
    def display_final_results(self):
        """Отображение финальных результатов"""
        os.system('cls' if os.name == 'nt' else 'clear')
        
        print("+------------+----------+")
        print("| Студент    |  Статус  |")
        print("+------------+----------+")
        
        passed_students = [s for s in self.students if s.status == "Сдал"]
        failed_students = [s for s in self.students if s.status == "Провалил"]
        
        for student in passed_students:
            print(f"| {student.name:<10} | {student.status:<8} |")
        
        for student in failed_students:
            print(f"| {student.name:<10} | {student.status:<8} |")
        
        print("+------------+----------+")
        print()
        
        # Финальная таблица экзаменаторов
        print("+-------------+-----------------+---------+--------------+")
        print("| Экзаменатор | Всего студентов | Завалил | Время работы |")
        print("+-------------+-----------------+---------+--------------+")
        
        for examiner in self.examiners:
            with examiner.lock:
                print(f"| {examiner.name:<11} | {examiner.total_students:<15} | {examiner.failed_students:<7} | {examiner.work_time:<10.2f} |")
        
        print("+-------------+-----------------+---------+--------------+")
        print()
        
        total_time = time.time() - self.exam_start_time
        print(f"Время с момента начала экзамена и до момента его завершения: {total_time:.2f}")
        
        # Лучшие студенты (быстрее всех сдали)
        passed_with_time = [(s, s.exam_end_time - s.exam_start_time) 
                           for s in self.students if s.status == "Сдал" and s.exam_end_time]
        if passed_with_time:
            fastest_time = min(time for _, time in passed_with_time)
            best_students = [s.name for s, t in passed_with_time if t == fastest_time]
            print(f"Имена лучших студентов: {', '.join(best_students)}")
        
        examiner_stats = []
        for examiner in self.examiners:
            with examiner.lock:
                if examiner.total_students > 0:
                    fail_rate = examiner.failed_students / examiner.total_students
                    examiner_stats.append((examiner, fail_rate))
        
        if examiner_stats:
            min_fail_rate = min(rate for _, rate in examiner_stats)
            best_examiners = [examiner.name for examiner, rate in examiner_stats if rate == min_fail_rate]
            print(f"Имена лучших экзаменаторов: {', '.join(best_examiners)}")
        
        failed_with_time = [(s, s.exam_end_time) for s in self.students 
                           if s.status == "Провалил" and s.exam_end_time]
        if failed_with_time:
            earliest_fail = min(time for _, time in failed_with_time)
            expelled_students = [s.name for s, t in failed_with_time if t == earliest_fail]
            print(f"Имена студентов, которых после экзамена отчислят: {', '.join(expelled_students)}")
        
        question_stats = []
        for question in self.questions:
            if question.total_attempts > 0:
                success_rate = question.correct_answers / question.total_attempts
                question_stats.append((question, success_rate))
        
        if question_stats:
            max_success_rate = max(rate for _, rate in question_stats)
            best_questions = [q.text for q, rate in question_stats if rate == max_success_rate]
            print(f"Лучшие вопросы: {', '.join(best_questions)}")
        
        total_passed = len(passed_students)
        total_students = len(self.students)
        success_rate = total_passed / total_students if total_students > 0 else 0
        
        if success_rate > 0.85:
            print("Вывод: экзамен удался")
        else:
            print("Вывод: экзамен не удался")
    
    def run_simulation(self):
        """Запуск симуляции экзамена"""
        print("Загрузка данных...")
        self.load_data()
        
        print("Начало экзамена...")
        
        status_thread = threading.Thread(target=self.display_current_status)
        status_thread.daemon = True
        status_thread.start()
        
        threads = []
        for examiner in self.examiners:
            thread = threading.Thread(target=self.examiner_process, args=(examiner,))
            thread.daemon = True
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join()
        
        time.sleep(1)
        
        self.display_final_results()

if __name__ == "__main__":
    simulation = ExamSimulation()
    simulation.run_simulation()