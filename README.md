<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=3b82f6&height=180&section=header&text=Echoes%20of%20us&fontSize=55&fontColor=ffffff&animation=fadeIn&desc=Telegram%20Chat%20Analytics%20Bot&descAlignY=75&descSize=20" width="100%" alt="Echoes of us banner"/>

</div>
<div align="center">

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3.x-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![matplotlib](https://img.shields.io/badge/matplotlib-PNG%20charts-11557c?style=for-the-badge)
![Render](https://img.shields.io/badge/Deploy-Render.com-46E3B7?style=for-the-badge&logo=render&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

</div>
# echoes-of-us
Наш инструмент для анализа и красивой визуализации истории личных переписок. Превратите тысячи сообщений в интерактивную историю ваших взаимоотношений.

**Echoes of Us** — Telegram-бот, который превращает обычный экспорт переписки (`result.json`) в наглядную и живую аналитику общения. Понятный отчёт с графиками, цифрами и живыми деталями: кто на самом деле «душа компании», во сколько чат кипит жизнью, какие сообщения собирают больше всего реакций, какие слова-паразиты, кто пишет длиннее всех и у кого самый громкий КАПС.

Проект разработан в рамках университетского курса командой из двух человек. С технической стороны это **stateless веб-сервис на Render.com**, который принимает файлы через **Telegram Webhook**, обрабатывает экспорт **до 20 МБ** и возвращает текстовый отчёт вместе с набором графиков. Постоянная база данных не используется — данные обрабатываются «на лету» и не хранятся.

## 🌟 Основные возможности

### 📊 Сводная статистика
- Количество сообщений, участников, анализируемый период и общее число реакций.
- Определение самого активного часа.
- **Топ-5 сообщений по реакциям** — самые вирусные шутки, мемы и важные объявления с указанием автора, цитаты и числа реакций.

### 📈 Визуализация и графики
- **Количество сообщений по участникам** — горизонтальная столбчатая диаграмма.
- **Активность: день недели × час** — тепловая карта, показывающая, когда чат действительно живёт.
- **Средняя длина сообщения (символов)** по участникам — показывает, кто пишет коротко и по делу, а кто — целые трактаты.

### 🧠 NLP-анализ и манера речи
- **Слова-паразиты**.
- **Эмоции и проорчества:**
  - самый любопытный участник;
  - самый громкий участник;
  - **«Ванга чата»** — участник с наибольшим числом предсказаний.
- **Облако тегов:** самые частые слова в переписке.
- **Топ-10 биграмм:** устойчивые словосочетания.
- **Интенсивность КАПСА:** общий процент сообщений в верхнем регистре и рейтинг участников по доле КАПСА.

### 🛡️ Надёжность и приватность
- Ограничение размера файла — до **20 МБ**.
- Безопасная обработка ошибок: битые файлы, превышение размера, неверный формат — бот корректно сообщает о проблеме вместо падения.
- Приватность: постоянное хранение переписок в базе данных не предусмотрено, личные данные не передаются третьим лицам.

## ⚙️ Как это работает
1. Пользователь отправляет боту экспорт Telegram в формате `result.json`.
  <img width="597" height="680" alt="изображение" src="https://github.com/user-attachments/assets/cfea6c15-6fc2-495a-b365-7b9823cb569c" />
3. Telegram Webhook передаёт файл на stateless веб-сервис, развёрнутый на **Render.com**.
4. Сервис парсит историю сообщений, считает статистику, извлекает реакции, вопросы/восклицания/предсказания, слова-паразиты и биграммы.
<img width="567" height="822" alt="изображение" src="https://github.com/user-attachments/assets/5fcf9edb-6925-49e2-8538-a0800a1e2cdc" />
<img width="665" height="157" alt="изображение" src="https://github.com/user-attachments/assets/c68b3aae-2a18-48fa-bd66-23a07ed3f83b" />
6. Строятся графики: топ участников, тепловая карта активности, средняя длина сообщений, интенсивность КАПСА, топ биграмм.
<img width="1219" height="473" alt="изображение" src="https://github.com/user-attachments/assets/cbbd0840-6d07-411b-aa8a-66e013e3a16d" />
<img width="1270" height="641" alt="изображение" src="https://github.com/user-attachments/assets/b7888be6-4d33-469c-abde-e528aa836282" />
<img width="1210" height="472" alt="изображение" src="https://github.com/user-attachments/assets/de67d89d-a496-4290-9fc6-7d00bc338c5d" />
<img width="944" height="482" alt="изображение" src="https://github.com/user-attachments/assets/a5eae7ad-c70b-4322-a8e7-44879e0d82f7" />
<img width="1128" height="470" alt="изображение" src="https://github.com/user-attachments/assets/84a6e05e-ff7d-4a04-ad6d-066ef1d3d4b1" />
<img width="1071" height="471" alt="изображение" src="https://github.com/user-attachments/assets/5ceec858-e453-472a-b172-41fd867a52fb" />
8. Бот возвращает текстовый отчёт с эмодзи-разделами и прикреплённые изображения с графиками.
## 📦 Быстрый старт

1. Клонируйте репозиторий:
   ```bash
   git clone https://github.com/reyvii/echoes-of-us
   cd echoes-of-us
   ```
2. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
3. Задайте переменные окружения и запустите бота:
   ```powershell
   $env:BOT_TOKEN="ваш_токен_от_BotFather"
   $env:WEBHOOK_URL="https://ваш-сервис.onrender.com"
   python bot.py
   ```

## 🔒 Безопасность и конфиденциальность

Проект работает полностью на стороне клиента (или локально). Ваши файлы экспорта переписок не отправляются на сторонние серверы и не сохраняются в облаке.

## 📄 Лицензия

Этот проект распространяется под лицензией MIT. Подробности в файле [LICENSE](LICENSE).
