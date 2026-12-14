import time
from typing import Dict, List, Tuple


class MooreMachine:

    def __init__(self) -> None:
        self.state: str = "IDLE"
        self.outputs: Dict[str, str] = {
            "IDLE": "Ожидание карты",
            "CARD_RETURN": "Возврат карты. Ожидание новой карты",
            "PIN_ENTRY": "Запрос ввода ПИН-кода",
            "SELECT_OPERATION": "Отображение меню операций",
            "DISPENSE_CASH": "Выдача наличных",
            "ERROR": "Ошибка: неверный ПИН-код",
        }
        self.transitions: Dict[Tuple[str, str], str] = {
            ("IDLE", "insert_card"): "PIN_ENTRY",
            ("CARD_RETURN", "insert_card"): "PIN_ENTRY",
            ("PIN_ENTRY", "correct_pin"): "SELECT_OPERATION",
            ("PIN_ENTRY", "wrong_pin"): "ERROR",
            ("PIN_ENTRY", "cancel"): "CARD_RETURN",
            ("SELECT_OPERATION", "select_withdraw"): "DISPENSE_CASH",
            ("SELECT_OPERATION", "cancel"): "CARD_RETURN",
            ("DISPENSE_CASH", "cash_taken"): "CARD_RETURN",
            ("ERROR", "reset"): "CARD_RETURN",
        }

    def transition(self, event: str) -> None:
        self.state = self.transitions.get((self.state, event), self.state)

    def get_output(self) -> str:
        return self.outputs[self.state]


class MealyMachine:

    def __init__(self) -> None:
        self.state: str = "IDLE"
        self.transitions: Dict[Tuple[str, str], Tuple[str, str]] = {
            ("IDLE", "insert_card"): ("PIN_ENTRY", "Запрос ввода ПИН-кода"),
            ("PIN_ENTRY", "correct_pin"): ("SELECT_OPERATION", "Отображение меню операций"),
            ("PIN_ENTRY", "wrong_pin"): ("ERROR", "Ошибка: неверный ПИН-код"),
            ("PIN_ENTRY", "cancel"): ("IDLE", "Возврат карты"),
            ("SELECT_OPERATION", "select_withdraw"): ("DISPENSE_CASH", "Выдача наличных"),
            ("SELECT_OPERATION", "cancel"): ("IDLE", "Возврат карты"),
            ("DISPENSE_CASH", "cash_taken"): ("IDLE", "Операция завершена, возврат карты"),
            ("ERROR", "reset"): ("IDLE", "Сброс ошибки, возврат карты"),
        }

    def process(self, event: str) -> str:
        result = self.transitions.get((self.state, event))
        if result is None:
            return "Недопустимое событие"
        self.state, action = result
        return action


class TuringMachine:

    def __init__(self, tape_str: str) -> None:
        self.tape: List[str] = list(tape_str) if tape_str else ["_"]
        self.head: int = 0
        self.state: str = "q_find_sep"
        self.steps: int = 0

        self.rules: Dict[Tuple[str, str], Tuple[str, str, str]] = {
            ("q_find_sep", "1"): ("q_find_sep", "1", "R"),
            ("q_find_sep", "X"): ("q_find_sep", "X", "R"),
            ("q_find_sep", "#"): ("q_check_right", "#", "R"),

            ("q_check_right", "X"): ("q_check_right", "X", "R"),
            ("q_check_right", "1"): ("q_go_left_sep", "X", "L"),
            ("q_check_right", "_"): ("q_cleanup", "_", "L"),

            ("q_go_left_sep", "X"): ("q_go_left_sep", "X", "L"),
            ("q_go_left_sep", "#"): ("q_sub_balance", "#", "L"),

            ("q_sub_balance", "X"): ("q_sub_balance", "X", "L"),
            ("q_sub_balance", "1"): ("q_find_sep", "X", "R"),
            ("q_sub_balance", "_"): ("q_error", "E", "S"),

            ("q_cleanup", "X"): ("q_cleanup", "_", "L"),
            ("q_cleanup", "#"): ("q_cleanup", "_", "L"),
            ("q_cleanup", "1"): ("q_accept", "1", "S"),
            ("q_cleanup", "_"): ("q_accept", "_", "S"),
        }

    def step(self) -> bool:
        if self.state in ("q_accept", "q_error"):
            return False

        if self.head < 0:
            self.tape.insert(0, "_")
            self.head = 0
        elif self.head >= len(self.tape):
            self.tape.append("_")

        symbol = self.tape[self.head]
        rule = self.rules.get((self.state, symbol))
        if rule is None:
            self.state = "q_error"
            return False

        new_state, write_sym, move = rule
        self.tape[self.head] = write_sym
        self.state = new_state

        if move == "R":
            self.head += 1
        elif move == "L":
            self.head -= 1

        self.steps += 1
        return True

    def run(self, max_steps: int = 1000) -> Tuple[str, str, int]:
        while self.steps < max_steps and self.step():
            pass
        result_tape = "".join(self.tape).strip("_")
        return self.state, result_tape, self.steps


def benchmark(iterations: int = 10_000) -> Tuple[float, float]:
    events = [
        "insert_card", "wrong_pin", "reset",
        "insert_card", "correct_pin", "select_withdraw", "cash_taken",
        "insert_card", "correct_pin", "cancel",
    ]

    moore = MooreMachine()
    start_moore = time.perf_counter()
    for _ in range(iterations):
        for event in events:
            moore.transition(event)
            _ = moore.get_output()
    moore_time = time.perf_counter() - start_moore

    mealy = MealyMachine()
    start_mealy = time.perf_counter()
    for _ in range(iterations):
        for event in events:
            _ = mealy.process(event)
    mealy_time = time.perf_counter() - start_mealy

    return moore_time, mealy_time


def main() -> None:
    print("=== Демонстрация работы автоматов (Банкомат) ===")
    demo_events = [
        "insert_card", "wrong_pin", "reset",
        "insert_card", "correct_pin", "select_withdraw", "cash_taken",
    ]
    moore = MooreMachine()
    mealy = MealyMachine()
    print(f"Начальное состояние Мура: [{moore.state}] -> {moore.get_output()}")
    for event in demo_events:
        moore.transition(event)
        moore_out = moore.get_output()
        mealy_out = mealy.process(event)
        print(
            f"Событие: {event:15s} | "
            f"Мура: [{moore.state:16s}] {moore_out} | "
            f"Мили: [{mealy.state:16s}] {mealy_out}"
        )

    print("\n=== Сравнение производительности (10 000 циклов = 100 000 событий) ===")
    moore_time, mealy_time = benchmark(10_000)
    print(f"Автомат Мура: {moore_time:.6f} сек")
    print(f"Автомат Мили: {mealy_time:.6f} сек")
    print(f"Автомат Мили быстрее в {moore_time / mealy_time:.2f} раза")

    print("\n=== Машина Тьюринга: списание средств с баланса ===")
    tests = [
        ("11111#11", "Баланс 5, снятие 2"),
        ("111#111", "Баланс 3, снятие 3"),
        ("11#1111", "Баланс 2, снятие 4"),
    ]
    for tape_in, desc in tests:
        tm = TuringMachine(tape_in)
        final_state, final_tape, steps = tm.run()
        if final_state == "q_accept":
            status = f"Успешно, остаток: '{final_tape}' ({len(final_tape)})"
        else:
            status = "Ошибка: недостаточно средств"
        print(f"{desc:20s} | Вход: {tape_in:9s} -> {status} (шагов: {steps})")


if __name__ == "__main__":
    main()
