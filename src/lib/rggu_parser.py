import asyncio
import matplotlib.pyplot as plt
from aiogram import Bot
from aiogram.types import FSInputFile
from aiogram.exceptions import TelegramNetworkError
from aiogram.client.session.aiohttp import AiohttpSession

import requests
import json

# Для серверных сред
import matplotlib
matplotlib.use('Agg')


async def get_schedule(start_day=None, finish_day=None, mode=1):
    type_par = {
        1: '08:45 - 10:05',
        2: '10:15 - 11:35',
        3: '12:10 - 13:30',
        4: '13:40 - 15:00',
        5: '15:35 - 16:55',
        6: '17:05 - 18:25',
        7: '18:50 - 20:10',
        8: '20:20 - 21:40',
    }

    # URL, куда отправляем запрос
    url = 'https://raspis.rggu.ru/api/Get_Schedule_Table'

    # Данные, которые отправляем (словарь Python)
    data = {
        'menuMode': 'teacher',
        'teacher': 9,
    }

    if not start_day or finish_day:
        data['intervalMode'] = mode
    if start_day and finish_day:
        data['intervalMode'] = 5
        data['startDate'] = '2025-10-06'
        data['endDate'] = '2025-10-13'

    # Отправляем POST‑запрос
    response = requests.post(url, data=data)

    # Выводим статус и ответ
    if response.status_code == 200:
        data = json.loads(response.text)
        try:
            st_date = data['tblData'][0]['date'][:-3]
            fi_date = data['tblData'][-1]['date'][:-3]
        except:
            return

        columns = ['Дата', 'Пара', 'Время', 'Курс', 'Аудитория', 'Дисциплина', 'Тип']
        data_text = []

        for i in data['tblData']:
            for j in i['pairs']:
                for k in j['flows']:
                    data_text.append([
                        i['date'],
                        j['pair'],
                        type_par[int(j['pair'])],  # время пары
                        k['course'],                 # курс
                        k['room'],                # аудитория
                        k['subject'],            # дисциплина
                        k['lessontype']          # тип занятия
                    ])
        if not data_text:
            return
        else:
            # Создаём фигуру и таблицу
            fig, ax = plt.subplots(figsize=(12, len(data_text)))  # Размер под количество строк
            ax.axis('tight')
            ax.axis('off')

            table = ax.table(
                cellText=data_text,
                colLabels=columns,
                cellLoc='center',
                loc='center',
                colWidths=[0.13, 0.05, 0.12, 0.05, 0.12, 0.5, 0.06]  # Ширина колонок
            )

            # Настраиваем шрифт и размер
            table.auto_set_font_size(False)
            table.set_fontsize(9)
            table.scale(1.0, 1.5)  # Вертикальный масштаб

            # Выделяем заголовок жирным
            for key, cell in table.get_celld().items():
                if key[0] == 0:  # Первая строка (заголовки)
                    cell.set_text_props(weight='bold')

            plt.savefig('my_graph.png', format='png', dpi=150, bbox_inches='tight', pad_inches=0.1)
            plt.close(fig)
        return f"Расписание с {st_date} по {fi_date}"

async def send_with_retry(token, msg, max_retries=3):
    session = AiohttpSession(
        timeout=30,  # секунд
        proxy=None  # если не нужен прокси
    )
    bot = Bot(token=token)
    for attempt in range(max_retries):
        try:
            if msg:
                await bot.send_photo(chat_id=687807958, photo=FSInputFile("my_graph.png"), caption=msg)
            else:
                await bot.send_message(687807958, "No data")
            print(1)
            await bot.session.close()  # Закрывает HTTP‑сессию
            return
        except TelegramNetworkError as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)  # Экспоненциальная задержка
        except Exception as e:
            print(f"Непредвиденная ошибка: {e}")
            await bot.session.close()  # Закрывает HTTP‑сессию
            break
    await bot.session.close()  # Закрывает HTTP‑сессию
