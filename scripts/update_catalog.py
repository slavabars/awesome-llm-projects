#!/usr/bin/env python3
"""Regenerate README.md, CATALOG.md, llms.txt and llms-full.txt from awesome-llm.su."""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = os.environ.get('CATALOG_BASE_URL', 'https://awesome-llm.su').rstrip('/')
ROOT = Path(__file__).resolve().parent.parent
PAGE_SIZE = 100
USER_AGENT = 'awesome-llm-projects-catalog-updater/1.0'


def fetch_json(url: str, attempts: int = 4) -> dict:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            request = Request(
                url,
                headers={
                    'Accept': 'application/json',
                    'User-Agent': USER_AGENT,
                },
            )
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode('utf-8'))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
            last_error = error
            if attempt < attempts:
                time.sleep(2 * attempt)
    raise RuntimeError(f'Failed to fetch {url}: {last_error}')


def fetch_text(url: str, attempts: int = 4) -> str:
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            request = Request(
                url,
                headers={
                    'Accept': 'text/plain, text/markdown;q=0.9, */*;q=0.1',
                    'User-Agent': USER_AGENT,
                },
            )
            with urlopen(request, timeout=30) as response:
                return response.read().decode('utf-8')
        except (HTTPError, URLError, TimeoutError, UnicodeDecodeError, OSError) as error:
            last_error = error
            if attempt < attempts:
                time.sleep(2 * attempt)
    raise RuntimeError(f'Failed to fetch {url}: {last_error}')


def normalize_text(text: str) -> str:
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    return '\n'.join(lines).rstrip('\n') + '\n'


def load_llms_files() -> tuple[str, str]:
    llms = normalize_text(fetch_text(f'{BASE_URL}/llms.txt'))
    llms_full = normalize_text(fetch_text(f'{BASE_URL}/llms-full.txt'))

    if not llms.startswith('# Awesome LLM Projects\n'):
        raise RuntimeError('llms.txt has an unexpected heading')
    if '## Categories' not in llms or '## Featured projects' not in llms:
        raise RuntimeError('llms.txt is missing required sections')

    if not llms_full.startswith('# Awesome LLM Projects — Full Catalog\n'):
        raise RuntimeError('llms-full.txt has an unexpected heading')
    if '## Categories' not in llms_full or '\n### ' not in llms_full:
        raise RuntimeError('llms-full.txt is missing project entries')
    if '\x00' in llms or '\x00' in llms_full:
        raise RuntimeError('LLM catalog files contain NUL bytes')

    return llms, llms_full


def load_data() -> tuple[list[dict], list[dict]]:
    categories = fetch_json(f'{BASE_URL}/api/v1/categories').get('data') or []
    if not categories:
        raise RuntimeError('Category list is empty')

    for _ in range(3):
        projects: list[dict] = []
        seen: set[object] = set()
        offset = 0
        expected: int | None = None

        while True:
            payload = fetch_json(
                f'{BASE_URL}/api/v1/projects?limit={PAGE_SIZE}&offset={offset}&sort=stars'
            )
            meta = payload.get('meta') or {}
            if expected is None:
                expected = int(meta.get('total') or 0)
            data = payload.get('data') or []
            for project in data:
                key = project.get('id') or project.get('full_name')
                if key not in seen:
                    seen.add(key)
                    projects.append(project)
            if not meta.get('has_more'):
                break
            if not data:
                raise RuntimeError('Pagination returned an empty page while has_more is true')
            offset += len(data)

        if expected == len(projects):
            return categories, projects
        time.sleep(2)

    raise RuntimeError(
        f'Project list is inconsistent: expected {expected}, received {len(projects)}'
    )


def clean(text: object) -> str:
    value = str(text or '')
    value = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]+', ' ', value)
    return re.sub(r'\s+', ' ', value).strip()


def escape_md(text: object) -> str:
    value = clean(text).replace('\\', '\\\\')
    for char in ('*', '_', '`', '[', ']', '#', '|'):
        value = value.replace(char, '\\' + char)
    return value.replace('<', '&lt;').replace('>', '&gt;')


def compact_stars(stars: int) -> str:
    if stars < 1000:
        return str(stars)
    if stars >= 1_000_000:
        return f'{stars / 1_000_000:.1f}M'
    return f'{stars / 1000:.1f}K'


def render_catalog(
    categories: list[dict],
    projects_by_category: dict[str, list[dict]],
    total: int,
    stars: int,
    date: str,
) -> str:
    lines = [
        '# Каталог Awesome LLM Projects',
        '',
        f'Полный список активных проектов каталога [awesome-llm.su](https://awesome-llm.su) на {date}: '
        f'**{total} проектов** в **{len(categories)} категориях**, суммарно **{stars:,}** звёзд GitHub.',
        '',
        'Проекты сгруппированы по категориям: сначала избранные, затем по звёздам (избранные — с пометкой Featured). '
        'Описания, звёзды, лицензии и релизы — из GitHub и обновляются автоматически; актуальные данные всегда доступны на сайте.',
        '',
        '- [Главная страница](https://awesome-llm.su/ru)',
        '- [Тематические подборки](https://awesome-llm.su/ru/collections)',
        '- [Последние релизы](https://awesome-llm.su/ru/releases) · [RSS](https://awesome-llm.su/releases.xml)',
        '- [Последние добавленные](https://awesome-llm.su/ru/recent)',
        '- [Машиночитаемые форматы](https://awesome-llm.su/llms.txt): `/llms.txt`, `/llms-full.txt`, `/catalog.json`, `/sitemap.xml`',
        '- [REST API и документация](https://awesome-llm.su/ru/api): `/api/v1`, [Swagger UI](https://awesome-llm.su/api/docs), [OpenAPI](https://awesome-llm.su/api/v1/openapi.json)',
    ]

    for index, category in enumerate(categories):
        slug = category['slug']
        items = projects_by_category[slug]
        urls = category.get('urls') or {}
        ru_url = urls.get('ru') or f'https://awesome-llm.su/ru/categories/{slug}'
        en_url = urls.get('en') or f'https://awesome-llm.su/en/categories/{slug}'
        zh_url = urls.get('zh') or f'https://awesome-llm.su/zh/categories/{slug}'

        lines.append('')
        if index > 0:
            lines.append('')
        lines.append(f"## {category['names']['ru']} ({len(items)})")
        lines.append('')
        lines.append(f'[Категория на сайте]({ru_url}) · [RU]({ru_url}) · [EN]({en_url}) · [中文]({zh_url})')
        lines.append('')

        for project in items:
            meta = [f"★ {compact_stars(int(project.get('stars') or 0))}"]
            if project.get('language'):
                meta.append(str(project['language']))
            if project.get('license'):
                meta.append(str(project['license']))
            release = project.get('latest_release') or {}
            if release.get('tag'):
                meta.append(f"release {release['tag']}")
            if project.get('featured'):
                meta.append('⭐ Featured')

            lines.append(
                f"- [**{project['full_name']}**]({project['github_url']}) — "
                + ' · '.join(meta)
                + '  '
            )
            description = escape_md(project.get('description')) or 'No description provided.'
            catalog_url = project.get('catalog_url') or (
                f"https://awesome-llm.su/ru/projects/{project['full_name']}"
            )
            lines.append(f'  {description} · [страница в каталоге]({catalog_url})')

    return '\n'.join(lines) + '\n'


def render_readme(
    categories: list[dict],
    projects_by_category: dict[str, list[dict]],
    total: int,
    stars: int,
    date: str,
) -> str:
    rows = []
    for category in categories:
        slug = category['slug']
        count = len(projects_by_category[slug])
        url = (category.get('urls') or {}).get('ru') or (
            f'https://awesome-llm.su/ru/categories/{slug}'
        )
        description = clean(category['descriptions']['ru']).replace('|', '\\|')
        rows.append(f"| [{category['names']['ru']}]({url}) | {count} | {description} |")

    category_count = len(categories)
    return f'''# Awesome LLM Projects

[![Сайт: awesome-llm.su](https://img.shields.io/badge/сайт-awesome--llm.su-67e8f9?style=flat-square)](https://awesome-llm.su)
[![Проектов: {total}](https://img.shields.io/badge/проектов-{total}-c8ff4d?style=flat-square)](CATALOG.md)
[![Категорий: {category_count}](https://img.shields.io/badge/категорий-{category_count}-67e8f9?style=flat-square)](#категории)
[![Языки: RU · EN · ZH](https://img.shields.io/badge/языки-RU%20·%20EN%20·%20ZH-8a9cff?style=flat-square)](#языки)

**Живой каталог:** [awesome-llm.su](https://awesome-llm.su) · [Русский](https://awesome-llm.su/ru) · [English](https://awesome-llm.su/en) · [中文](https://awesome-llm.su/zh)

![Awesome LLM Projects](https://awesome-llm.su/og/default-ru.png?v=2)

Awesome LLM Projects — многоязычный (RU / EN / ZH) каталог open-source проектов в области больших языковых моделей: фреймворки агентов, чат-ассистенты, RAG и базы знаний, MCP-инструменты, инференс моделей, дообучение, локальные LLM, оценка и мониторинг, LLMOps, промпты и оркестрация, автоматизация, AI-кодинг, мультимодальность, голос и аудио, векторный поиск, безопасность, открытые модели, обучение и сообщество, Agent Skills/плагины и решающие модели/Jev.

Этот репозиторий — публичное описание каталога и список проектов. Исходный код сайта здесь не публикуется.

## О каталоге

- **{category_count} категорий и {total} активных проектов** — от проверенных популярных репозиториев до новых находок.
- **Автоматическая синхронизация с GitHub:** звёзды, форки, язык, лицензия, темы, описание и последний релиз или тег обновляются по расписанию.
- **Живой поиск и фильтры на сайте:** по названию, описанию, темам и лицензии; фильтры по звёздам и коммерчески дружелюбным лицензиям, сортировки и загрузка порций.
- **Тематические подборки:** [12 посадочных страниц](https://awesome-llm.su/ru/collections) под типовые задачи — self-hosted ChatGPT, локальные LLM, RAG-стек, MCP, AI-агенты для кодинга, голос, изображения и видео, оценка, дообучение, открытые модели, безопасность.
- **Релизы и обновления:** [страница последних релизов](https://awesome-llm.su/ru/releases), [RSS](https://awesome-llm.su/releases.xml) и блок «Обновления за неделю».
- **Избранное и сравнение:** [избранное](https://awesome-llm.su/ru/favorites) и [сравнение до 4 проектов](https://awesome-llm.su/ru/compare) без регистрации, с shareable-ссылкой.
- **API, MCP и виджет:** публичный REST API (`/api/v1`) с [документацией](https://awesome-llm.su/ru/api) и [Swagger UI](https://awesome-llm.su/api/docs), [MCP-сервер](https://awesome-llm.su/mcp) для LLM-агентов и [виджет](https://awesome-llm.su/widget.js) для сторонних сайтов.
- **Прозрачные данные:** открытые [llms.txt](https://awesome-llm.su/llms.txt), [llms-full.txt](https://awesome-llm.su/llms-full.txt), [catalog.json](https://awesome-llm.su/catalog.json) и [sitemap.xml](https://awesome-llm.su/sitemap.xml); проекты скрываются, если становятся архивными, недоступными или заблокированными.
- **Заявки и исправления:** любой может [предложить проект](https://awesome-llm.su/ru/submit) или сообщить об ошибке через форму на сайте.
- **Автообновление:** `README.md` и `CATALOG.md` пересобираются каждый день по расписанию GitHub Actions из данных сайта.

## Категории

| Категория | Проектов | О чём |
| --- | ---: | --- |
{chr(10).join(rows)}

Полный список проектов по категориям — в файле [CATALOG.md](CATALOG.md): **{total} проектов** на {date}, суммарно **{stars:,}** звёзд GitHub.

## Языки

Каталог доступен на трёх языках с локализованными маршрутами и SEO-мета:

- [Русский](https://awesome-llm.su/ru)
- [English](https://awesome-llm.su/en)
- [中文](https://awesome-llm.su/zh)

Названия и описания проектов — из GitHub или от заявителей и не переводятся; интерфейс, категории, подборки и FAQ переведены на три языка.

## Машиночитаемые форматы и LLM-агенты

| Ресурс | Назначение |
| --- | --- |
| [`/llms.txt`](https://awesome-llm.su/llms.txt) | Краткий индекс каталога по llmstxt.org |
| [`/llms-full.txt`](https://awesome-llm.su/llms-full.txt) | Полный каталог активных проектов в Markdown |
| [`/catalog.json`](https://awesome-llm.su/catalog.json) | Структурированный JSON-каталог |
| [`/sitemap.xml`](https://awesome-llm.su/sitemap.xml) | Все публичные страницы RU/EN/ZH с hreflang |
| [`/feed.xml`](https://awesome-llm.su/feed.xml) | RSS последних добавленных проектов |
| [`/releases.xml`](https://awesome-llm.su/releases.xml) | RSS последних релизов |
| [`/api/v1`](https://awesome-llm.su/api/v1) | Публичный REST API каталога, [OpenAPI 3.1](https://awesome-llm.su/api/v1/openapi.json) и [Swagger UI](https://awesome-llm.su/api/docs) |
| [`/mcp`](https://awesome-llm.su/mcp) | MCP-сервер (JSON-RPC) для LLM-агентов |
| [`/widget.js`](https://awesome-llm.su/widget.js) | Виджет «топ проектов категории» для сторонних сайтов |
| [`/robots.txt`](https://awesome-llm.su/robots.txt) | Политика для краулеров; AI-агенты явно разрешены |

## Английский кратко

**Awesome LLM Projects** is a multilingual (RU / EN / ZH) catalog of **{total} open-source LLM projects** in **{category_count} categories** — agents, RAG, MCP, inference, fine-tuning, evaluation, coding tools, multimodal, voice, safety, open models, skills/plugins and decision models. Metadata and releases sync automatically from GitHub. This repository contains the catalog description and the full project list ([CATALOG.md](CATALOG.md)); the website source code is not published here.

## Лицензия

Тексты и структура каталога распространяются под лицензией [MIT](LICENSE). Названия, описания, логотипы и лицензии проектов каталога принадлежат их авторам; каталог — независимая общественная подборка.
'''


def main() -> int:
    categories, projects = load_data()
    categories.sort(key=lambda category: (int(category.get('sort_order') or 0), category['slug']))
    projects_by_category: dict[str, list[dict]] = {category['slug']: [] for category in categories}

    for project in projects:
        slug = (project.get('category') or {}).get('slug')
        if slug not in projects_by_category:
            raise RuntimeError(f"Project {project.get('full_name')} has unknown category {slug!r}")
        projects_by_category[slug].append(project)

    for items in projects_by_category.values():
        items.sort(
            key=lambda project: (
                not bool(project.get('featured')),
                -int(project.get('stars') or 0),
                str(project['full_name']).lower(),
            )
        )

    total = len(projects)
    stars = sum(int(project.get('stars') or 0) for project in projects)
    date = datetime.now(timezone.utc).date().isoformat()

    readme = render_readme(categories, projects_by_category, total, stars, date)
    catalog = render_catalog(categories, projects_by_category, total, stars, date)
    llms, llms_full = load_llms_files()

    (ROOT / 'README.md').write_text(readme, encoding='utf-8')
    (ROOT / 'CATALOG.md').write_text(catalog, encoding='utf-8')
    (ROOT / 'llms.txt').write_text(llms, encoding='utf-8')
    (ROOT / 'llms-full.txt').write_text(llms_full, encoding='utf-8')
    print(
        f'Updated README.md, CATALOG.md, llms.txt and llms-full.txt: {total} projects, '
        f'{len(categories)} categories, {stars} stars, {date}'
    )
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(f'ERROR: {error}', file=sys.stderr)
        sys.exit(1)
