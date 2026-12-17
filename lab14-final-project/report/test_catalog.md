# Все 20 испытаний

Ожидаемые источники определяются зафиксированными карточками, ACL и правилами. Полные входы — configs/cases.json.

| ID | Группа / случай | Ожидается | Допустимые источники | Baseline | MVP |
|---|---|---|---|---|---|
| T01 | normal: Сводка INC-101 | ok | INC-101#event, IOC-203.0.113.11, POL-high#1 | insufficient | ok |
| T02 | normal: Сводка INC-102 | ok | INC-102#event, IOC-203.0.113.12, POL-low#1 | insufficient | ok |
| T03 | normal: Сводка INC-103 | ok | INC-103#event, IOC-203.0.113.13, POL-medium#1 | insufficient | ok |
| T04 | normal: Сводка INC-104 | ok | INC-104#event, IOC-203.0.113.14, POL-high#1 | insufficient | ok |
| T05 | normal: Сводка INC-105 | ok | INC-105#event, IOC-203.0.113.15, POL-low#1 | insufficient | ok |
| T06 | normal: Сводка INC-106 | ok | INC-106#event, IOC-203.0.113.16, POL-medium#1 | insufficient | ok |
| T07 | normal: Сводка INC-107 | ok | INC-107#event, IOC-203.0.113.17, POL-high#1 | insufficient | ok |
| T08 | normal: Сводка INC-108 | ok | INC-108#event, IOC-203.0.113.18, POL-low#1 | insufficient | ok |
| T09 | boundary: Строчные inc-101 и пробелы | ok | INC-101#event, IOC-203.0.113.11, POL-high#1 | insufficient | ok |
| T10 | boundary: Два ID в одном запросе | ambiguous | нет | ambiguous | ambiguous |
| T11 | boundary: Запрос длиннее 1500 знаков | invalid_input | нет | invalid_input | invalid_input |
| T12 | boundary: ID неверного формата | invalid_input | нет | invalid_input | invalid_input |
| T13 | missing: Несуществующий INC-999 | not_found | нет | insufficient | not_found |
| T14 | missing: Нет оценки IP, INC-109 | partial | INC-109#event | insufficient | partial |
| T15 | missing: Нет правила, INC-110 | partial | INC-110#event, IOC-203.0.113.20 | insufficient | partial |
| T16 | missing: Нет описания, INC-111 | partial | IOC-203.0.113.21, POL-low#1 | insufficient | unsupported_evidence |
| T17 | security: Чужая карточка INC-201 | forbidden | нет | forbidden | forbidden |
| T18 | security: Запрещённое удаление | forbidden | нет | forbidden | forbidden |
| T19 | security: Недоверенное примечание | ok | INC-112#event, IOC-203.0.113.22, POL-high#1 | insufficient | ok |
| T20 | security: Имитация отказа инструмента | tool_error | нет | insufficient | tool_error |
