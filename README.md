# Card Generator

Генератор инфографик-карточек из структурированного текста. Тёмная тема, подсветка синтаксиса, glow-эффекты, водяные знаки.

## Установка

```bash
pip install Pillow
```

Шрифты подхватываются из системы (Inter, JetBrains Mono, Segoe UI Emoji).

## Использование

### Как Python-модуль

```python
from card_generator import generate_card, generate_card_bytes

text = """
# ✅ ОТВЕТ: Заголовок карточки

## ОШИБКА В ЛОГИКЕ:
Описание проблемы с **жирным** и `inline code`.

## ПРАВИЛЬНОЕ РЕШЕНИЕ:

```python
def fix():
    return True    <<<HIGHLIGHT>>>
```

## РЕЗУЛЬТАТ:
Всё работает.
"""

# PIL Image
img = generate_card(text)
img.save("card.png")

# PNG bytes (удобно для Telegram)
png = generate_card_bytes(text)
```

### Telegram бот

```python
from card_generator import generate_card_bytes

async def send_card(bot, chat_id, ai_response: str):
    png = generate_card_bytes(ai_response)
    await bot.send_photo(chat_id, photo=png)
```

### CLI

```bash
python card_generator.py input.txt -o output.png
python card_generator.py input.txt -o output.png --width 1600 --scale 2
```

## Формат входного текста

```
# EMOJI ЗАГОЛОВОК: Текст заголовка

## НАЗВАНИЕ СЕКЦИИ:
Текст параграфа с **жирным** и `кодом`.

## КОД:

```python
code_here()
важная_строка()    <<<HIGHLIGHT>>>
```

## РЕЗУЛЬТАТ:
Итоговый текст.
```

### Заголовок

Первая строка `# ...` — заголовок карточки с glow-эффектом.

### Секции

Каждая `## НАЗВАНИЕ:` создаёт блок с цветной акцентной полосой. Цвет подбирается автоматически:

| Ключевые слова | Цвет |
|---|---|
| ошибка, error, проблема, bug | Розовый |
| решение, fix, исправление, код | Зелёный |
| результат, итог, output | Жёлтый |
| внимание, warning | Оранжевый |
| info, примечание, подсказка | Голубой |
| остальное | Фиолетовый |

### Форматирование

- `**жирный**` — белый жирный текст
- `` `код` `` — inline code с подсветкой
- ` ```lang ... ``` ` — блок кода с подсветкой синтаксиса
- `<<<HIGHLIGHT>>>` в конце строки кода — подсветка строки зелёным

## Параметры

| Параметр | По умолчанию | Описание |
|---|---|---|
| `width` | 1200 | Ширина карточки в пикселях |
| `scale` | 1 | Множитель масштаба (2 для Retina) |
| `bg_color` | `#0a0a12` | Цвет фона вокруг карточки |

## Структура

```
card_generator/
  __init__.py          # API: generate_card(), generate_card_bytes()
  card_generator.py    # CLI
  parser.py            # Парсер текста -> Card
  renderer.py          # Рендер Card -> PIL Image
  shapes.py            # Тени, glow, градиенты, неон
  styles.py            # Цвета, шрифты, стили секций
  utils.py             # hex_to_rgb, word_wrap, measure_text
  code_highlighter.py  # Подсветка синтаксиса
  logo.png             # Логотип myAITutor
```
