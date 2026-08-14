# Как сдать задание

Код и git-история уже собраны локально. Осталось выложить **публичный** репозиторий и написать на почту.

## 1. Создать репозиторий на GitHub и запушить

В терминале (нужен вход в GitHub):

```bash
cd "/Users/shanti/Desktop/internship/rag-knowledge-base"
gh auth login
gh repo create rag-knowledge-base --public --source=. --remote=origin --push
```

Если `gh` не сработает — создайте пустой **Public** репозиторий на github.com, затем:

```bash
cd "/Users/shanti/Desktop/internship/rag-knowledge-base"
git remote add origin https://github.com/CodeDuck07/rag-knowledge-base.git
git push -u origin main
```

Ветка `feature/rag-knowledge-base` уже слита в `main`. История коммитов должна быть видна на GitHub.

## 2. Письмо на 2778722@mail.ru

**Тема:** Тестовое задание 3 (RAG) — Тати Каризска

```
Здравствуйте!

Выполняю задание 3: RAG-система (поиск по базе знаний).

Репозиторий: https://github.com/CodeDuck07/rag-knowledge-base

В README — логика решения и алгоритм. Код в ветке feature/rag-knowledge-base, слияние в main, коммиты разбиты по шагам. LICENSE — MIT.

Как запустить: в README, раздел «Как запустить». Демо-регламент подхватывается сам; вопрос можно задать в браузере на http://127.0.0.1:8000 или через POST /ask.

С уважением,
Тати Каризска
Telegram: @CodeDuck07
```

Подставьте фактический URL, если назвали репозиторий иначе.
