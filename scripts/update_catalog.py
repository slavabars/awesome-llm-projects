#!/usr/bin/env python3
"""Regenerate README.md (English default), localized READMEs, CATALOG.md and LLM files."""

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
DEFAULT_LOCALE = 'en'
LOCALES = ('en', 'ru', 'zh')
README_FILES = {
    'en': 'README.md',
    'ru': 'README.ru.md',
    'zh': 'README.zh.md',
}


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
    categories = fetch_json(f'{BASE_URL}/api/v1/categories?locale={DEFAULT_LOCALE}').get('data') or []
    if not categories:
        raise RuntimeError('Category list is empty')

    for _ in range(3):
        projects: list[dict] = []
        seen: set[object] = set()
        offset = 0
        expected: int | None = None

        while True:
            payload = fetch_json(
                f'{BASE_URL}/api/v1/projects?limit={PAGE_SIZE}&offset={offset}'
                f'&sort=stars&locale={DEFAULT_LOCALE}'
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


def localized(category: dict, field: str, locale: str) -> str:
    values = category.get(field) or {}
    return clean(values.get(locale) or values.get(DEFAULT_LOCALE) or category.get(field))


def category_url(category: dict, locale: str) -> str:
    urls = category.get('urls') or {}
    return urls.get(locale) or f"{BASE_URL}/{locale}/categories/{category['slug']}"


def project_url(project: dict, locale: str) -> str:
    urls = project.get('catalog_urls') or {}
    if urls.get(locale):
        return str(urls[locale])
    return f"{BASE_URL}/{locale}/projects/{project['full_name']}"


def page_language_switcher() -> str:
    return '[English](README.md) · [Русский](README.ru.md) · [中文](README.zh.md)'


README_TEXTS = {
    'en': {
        'badges': (
            f'[![Website: awesome-llm.su](https://img.shields.io/badge/website-awesome--llm.su-67e8f9?style=flat-square)](https://awesome-llm.su)\n'
            '[![Projects: {total}](https://img.shields.io/badge/projects-{total}-c8ff4d?style=flat-square)](CATALOG.md)\n'
            '[![Categories: {category_count}](https://img.shields.io/badge/categories-{category_count}-67e8f9?style=flat-square)](#categories)\n'
            '[![Languages: EN · RU · ZH](https://img.shields.io/badge/languages-EN%20·%20RU%20·%20ZH-8a9cff?style=flat-square)](#languages)'
        ),
        'live_label': '**Live catalog:**',
        'page_languages_label': '**Read this page in:**',
        'intro': (
            'Awesome LLM Projects is a multilingual (EN / RU / ZH) catalog of open-source projects in the field of '
            'large language models: agent frameworks, chat assistants, RAG and knowledge bases, MCP tools, model '
            'serving and inference, fine-tuning, local LLMs, evaluation and observability, LLMOps, prompts and '
            'orchestration, workflow automation, AI coding, multimodal generation, voice and audio, vector search, '
            'safety and guardrails, open models, learning and community, Agent Skills/plugins, and decision models/Jev.'
        ),
        'repo_note': (
            'This repository is the public description of the catalog and its project list. '
            'The website source code is not published here.'
        ),
        'about_heading': 'About the catalog',
        'about_bullets': (
            '- **{category_count} categories and {total} active projects** — from proven popular repositories to new discoveries.\n'
            '- **Automatic GitHub synchronization:** stars, forks, language, license, topics, description, and the latest release or tag are updated on a schedule.\n'
            '- **Live search and filters on the website:** by name, description, topics, and license; filters by stars and commercially friendly licenses, sorting, and incremental loading.\n'
            '- **Topic collections:** [12 landing pages](https://awesome-llm.su/en/collections) for common use cases — self-hosted ChatGPT, local LLMs, RAG stack, MCP, AI coding agents, voice, image and video generation, evaluation, fine-tuning, open models, and safety.\n'
            '- **Releases and updates:** [latest releases page](https://awesome-llm.su/en/releases), [RSS](https://awesome-llm.su/releases.xml), and a weekly “Updated this week” block.\n'
            '- **Favorites and comparison:** [favorites](https://awesome-llm.su/en/favorites) and [compare up to 4 projects](https://awesome-llm.su/en/compare) without registration, with a shareable link.\n'
            '- **API, MCP, and widget:** public REST API (`/api/v1`) with [documentation](https://awesome-llm.su/en/api) and [Swagger UI](https://awesome-llm.su/api/docs), [MCP server](https://awesome-llm.su/mcp) for LLM agents, and an embeddable [widget](https://awesome-llm.su/widget.js) for third-party websites.\n'
            '- **Transparent data:** public [llms.txt](https://awesome-llm.su/llms.txt), [llms-full.txt](https://awesome-llm.su/llms-full.txt), [catalog.json](https://awesome-llm.su/catalog.json), and [sitemap.xml](https://awesome-llm.su/sitemap.xml); projects are hidden if they become archived, unavailable, or blocked.\n'
            '- **Submissions and fixes:** anyone can [submit a project](https://awesome-llm.su/en/submit) or report an issue via the website form.\n'
            '- **Auto-updates:** `README.md`, `README.ru.md`, `README.zh.md`, and `CATALOG.md` are rebuilt daily by a scheduled GitHub Actions workflow from the website data.'
        ),
        'categories_heading': 'Categories',
        'table_header': '| Category | Projects | About |\n| --- | ---: | --- |',
        'catalog_note': (
            'The full project list by category is in [CATALOG.md](CATALOG.md): **{total} projects** as of {date}, '
            '**{stars:,}** GitHub stars in total.'
        ),
        'languages_heading': 'Languages',
        'languages_intro': (
            'The catalog is available in three languages with localized routes and SEO metadata:'
        ),
        'languages_list': (
            '- [English](https://awesome-llm.su/en)\n'
            '- [Русский](https://awesome-llm.su/ru)\n'
            '- [中文](https://awesome-llm.su/zh)'
        ),
        'languages_note': (
            'Project names and descriptions come from GitHub or from submitters and are not translated; the interface, '
            'categories, collections, and FAQ are translated into all three languages.'
        ),
        'machine_heading': 'Machine-readable formats and LLM agents',
        'machine_table': (
            '| Resource | Purpose |\n'
            '| --- | --- |\n'
            '| [`/llms.txt`](https://awesome-llm.su/llms.txt) | Concise catalog index following llmstxt.org |\n'
            '| [`/llms-full.txt`](https://awesome-llm.su/llms-full.txt) | Complete catalog of active projects in Markdown |\n'
            '| [`/catalog.json`](https://awesome-llm.su/catalog.json) | Structured JSON catalog |\n'
            '| [`/sitemap.xml`](https://awesome-llm.su/sitemap.xml) | All public RU/EN/ZH pages with hreflang |\n'
            '| [`/feed.xml`](https://awesome-llm.su/feed.xml) | RSS feed of the latest added projects |\n'
            '| [`/releases.xml`](https://awesome-llm.su/releases.xml) | RSS feed of the latest releases |\n'
            '| [`/api/v1`](https://awesome-llm.su/api/v1) | Public catalog REST API, [OpenAPI 3.1](https://awesome-llm.su/api/v1/openapi.json), and [Swagger UI](https://awesome-llm.su/api/docs) |\n'
            '| [`/mcp`](https://awesome-llm.su/mcp) | MCP server (JSON-RPC) for LLM agents |\n'
            '| [`/widget.js`](https://awesome-llm.su/widget.js) | Embeddable “top projects by category” widget for third-party websites |\n'
            '| [`/robots.txt`](https://awesome-llm.su/robots.txt) | Crawler policy; AI agents are explicitly allowed |'
        ),
        'license_heading': 'License',
        'license_text': (
            'Catalog texts and structure are licensed under the [MIT License](LICENSE). Project names, descriptions, '
            'logos, and licenses belong to their authors; the catalog is an independent community-curated list.'
        ),
    },
    'ru': {
        'badges': (
            '[![Сайт: awesome-llm.su](https://img.shields.io/badge/сайт-awesome--llm.su-67e8f9?style=flat-square)](https://awesome-llm.su)\n'
            '[![Проектов: {total}](https://img.shields.io/badge/проектов-{total}-c8ff4d?style=flat-square)](CATALOG.md)\n'
            '[![Категорий: {category_count}](https://img.shields.io/badge/категорий-{category_count}-67e8f9?style=flat-square)](#категории)\n'
            '[![Языки: EN · RU · ZH](https://img.shields.io/badge/языки-EN%20·%20RU%20·%20ZH-8a9cff?style=flat-square)](#языки)'
        ),
        'live_label': '**Живой каталог:**',
        'page_languages_label': '**Язык страницы:**',
        'intro': (
            'Awesome LLM Projects — многоязычный (EN / RU / ZH) каталог open-source проектов в области больших '
            'языковых моделей: фреймворки агентов, чат-ассистенты, RAG и базы знаний, MCP-инструменты, инференс '
            'моделей, дообучение, локальные LLM, оценка и мониторинг, LLMOps, промпты и оркестрация, автоматизация, '
            'AI-кодинг, мультимодальность, голос и аудио, векторный поиск, безопасность, открытые модели, обучение '
            'и сообщество, Agent Skills/плагины и решающие модели/Jev.'
        ),
        'repo_note': (
            'Этот репозиторий — публичное описание каталога и список проектов. '
            'Исходный код сайта здесь не публикуется.'
        ),
        'about_heading': 'О каталоге',
        'about_bullets': (
            '- **{category_count} категорий и {total} активных проектов** — от проверенных популярных репозиториев до новых находок.\n'
            '- **Автоматическая синхронизация с GitHub:** звёзды, форки, язык, лицензия, темы, описание и последний релиз или тег обновляются по расписанию.\n'
            '- **Живой поиск и фильтры на сайте:** по названию, описанию, темам и лицензии; фильтры по звёздам и коммерчески дружелюбным лицензиям, сортировки и загрузка порций.\n'
            '- **Тематические подборки:** [12 посадочных страниц](https://awesome-llm.su/ru/collections) под типовые задачи — self-hosted ChatGPT, локальные LLM, RAG-стек, MCP, AI-агенты для кодинга, голос, изображения и видео, оценка, дообучение, открытые модели, безопасность.\n'
            '- **Релизы и обновления:** [страница последних релизов](https://awesome-llm.su/ru/releases), [RSS](https://awesome-llm.su/releases.xml) и блок «Обновления за неделю».\n'
            '- **Избранное и сравнение:** [избранное](https://awesome-llm.su/ru/favorites) и [сравнение до 4 проектов](https://awesome-llm.su/ru/compare) без регистрации, с shareable-ссылкой.\n'
            '- **API, MCP и виджет:** публичный REST API (`/api/v1`) с [документацией](https://awesome-llm.su/ru/api) и [Swagger UI](https://awesome-llm.su/api/docs), [MCP-сервер](https://awesome-llm.su/mcp) для LLM-агентов и [виджет](https://awesome-llm.su/widget.js) для сторонних сайтов.\n'
            '- **Прозрачные данные:** открытые [llms.txt](https://awesome-llm.su/llms.txt), [llms-full.txt](https://awesome-llm.su/llms-full.txt), [catalog.json](https://awesome-llm.su/catalog.json) и [sitemap.xml](https://awesome-llm.su/sitemap.xml); проекты скрываются, если становятся архивными, недоступными или заблокированными.\n'
            '- **Заявки и исправления:** любой может [предложить проект](https://awesome-llm.su/ru/submit) или сообщить об ошибке через форму на сайте.\n'
            '- **Автообновление:** `README.md`, `README.ru.md`, `README.zh.md` и `CATALOG.md` пересобираются каждый день по расписанию GitHub Actions из данных сайта.'
        ),
        'categories_heading': 'Категории',
        'table_header': '| Категория | Проектов | О чём |\n| --- | ---: | --- |',
        'catalog_note': (
            'Полный список проектов по категориям — в файле [CATALOG.md](CATALOG.md) (на английском): '
            '**{total} проектов** на {date}, суммарно **{stars:,}** звёзд GitHub.'
        ),
        'languages_heading': 'Языки',
        'languages_intro': (
            'Каталог доступен на трёх языках с локализованными маршрутами и SEO-мета:'
        ),
        'languages_list': (
            '- [English](https://awesome-llm.su/en)\n'
            '- [Русский](https://awesome-llm.su/ru)\n'
            '- [中文](https://awesome-llm.su/zh)'
        ),
        'languages_note': (
            'Названия и описания проектов — из GitHub или от заявителей и не переводятся; интерфейс, категории, '
            'подборки и FAQ переведены на три языка.'
        ),
        'machine_heading': 'Машиночитаемые форматы и LLM-агенты',
        'machine_table': (
            '| Ресурс | Назначение |\n'
            '| --- | --- |\n'
            '| [`/llms.txt`](https://awesome-llm.su/llms.txt) | Краткий индекс каталога по llmstxt.org |\n'
            '| [`/llms-full.txt`](https://awesome-llm.su/llms-full.txt) | Полный каталог активных проектов в Markdown |\n'
            '| [`/catalog.json`](https://awesome-llm.su/catalog.json) | Структурированный JSON-каталог |\n'
            '| [`/sitemap.xml`](https://awesome-llm.su/sitemap.xml) | Все публичные страницы RU/EN/ZH с hreflang |\n'
            '| [`/feed.xml`](https://awesome-llm.su/feed.xml) | RSS последних добавленных проектов |\n'
            '| [`/releases.xml`](https://awesome-llm.su/releases.xml) | RSS последних релизов |\n'
            '| [`/api/v1`](https://awesome-llm.su/api/v1) | Публичный REST API каталога, [OpenAPI 3.1](https://awesome-llm.su/api/v1/openapi.json) и [Swagger UI](https://awesome-llm.su/api/docs) |\n'
            '| [`/mcp`](https://awesome-llm.su/mcp) | MCP-сервер (JSON-RPC) для LLM-агентов |\n'
            '| [`/widget.js`](https://awesome-llm.su/widget.js) | Виджет «топ проектов категории» для сторонних сайтов |\n'
            '| [`/robots.txt`](https://awesome-llm.su/robots.txt) | Политика для краулеров; AI-агенты явно разрешены |'
        ),
        'license_heading': 'Лицензия',
        'license_text': (
            'Тексты и структура каталога распространяются под лицензией [MIT](LICENSE). Названия, описания, логотипы '
            'и лицензии проектов каталога принадлежат их авторам; каталог — независимая общественная подборка.'
        ),
    },
    'zh': {
        'badges': (
            '[![网站：awesome-llm.su](https://img.shields.io/badge/网站-awesome--llm.su-67e8f9?style=flat-square)](https://awesome-llm.su)\n'
            '[![项目：{total}](https://img.shields.io/badge/项目-{total}-c8ff4d?style=flat-square)](CATALOG.md)\n'
            '[![分类：{category_count}](https://img.shields.io/badge/分类-{category_count}-67e8f9?style=flat-square)](#分类)\n'
            '[![语言：EN · RU · ZH](https://img.shields.io/badge/语言-EN%20·%20RU%20·%20ZH-8a9cff?style=flat-square)](#语言)'
        ),
        'live_label': '**在线目录：**',
        'page_languages_label': '**本页语言：**',
        'intro': (
            'Awesome LLM Projects 是一个多语言（EN / RU / ZH）开源大语言模型项目目录，涵盖智能体框架、聊天助手、'
            'RAG 与知识库、MCP 工具、模型服务与推理、微调、本地 LLM、评估与可观测性、LLMOps、提示词与编排、'
            '工作流自动化、AI 编程、多模态生成、语音与音频、向量搜索、安全与护栏、开放模型、学习与社区、'
            'Agent Skills/插件以及决策模型/Jev。'
        ),
        'repo_note': '本仓库是目录的公开说明和项目列表，网站源代码不在此发布。',
        'about_heading': '关于目录',
        'about_bullets': (
            '- **{category_count} 个分类、{total} 个活跃项目**——从成熟的流行仓库到新发现的优质项目。\n'
            '- **自动同步 GitHub：** 星标、fork、语言、许可证、主题、描述和最新发布或标签会按计划自动更新。\n'
            '- **网站上的实时搜索与筛选：** 按名称、描述、主题和许可证搜索；支持按星标和商业友好许可证筛选、排序以及分批加载。\n'
            '- **专题合集：** [12 个专题页面](https://awesome-llm.su/zh/collections)，覆盖自托管 ChatGPT、本地 LLM、RAG 技术栈、MCP、AI 编程智能体、语音、图像与视频生成、评估、微调、开放模型和安全等常见场景。\n'
            '- **发布与更新：** [最新发布页面](https://awesome-llm.su/zh/releases)、[RSS](https://awesome-llm.su/releases.xml) 以及“本周更新”模块。\n'
            '- **收藏与对比：** 无需注册即可使用[收藏](https://awesome-llm.su/zh/favorites)和[最多 4 个项目对比](https://awesome-llm.su/zh/compare)，并支持分享链接。\n'
            '- **API、MCP 与小组件：** 公开 REST API（`/api/v1`）及[文档](https://awesome-llm.su/zh/api)和 [Swagger UI](https://awesome-llm.su/api/docs)，面向 LLM 智能体的 [MCP 服务器](https://awesome-llm.su/mcp)，以及可嵌入第三方网站的[小组件](https://awesome-llm.su/widget.js)。\n'
            '- **透明数据：** 公开的 [llms.txt](https://awesome-llm.su/llms.txt)、[llms-full.txt](https://awesome-llm.su/llms-full.txt)、[catalog.json](https://awesome-llm.su/catalog.json) 和 [sitemap.xml](https://awesome-llm.su/sitemap.xml)；归档、不可用或被屏蔽的项目会被隐藏。\n'
            '- **提交与纠错：** 任何人都可以通过网站表单[提交项目](https://awesome-llm.su/zh/submit)或报告问题。\n'
            '- **自动更新：** `README.md`、`README.ru.md`、`README.zh.md` 和 `CATALOG.md` 每天由 GitHub Actions 定时根据网站数据重新生成。'
        ),
        'categories_heading': '分类',
        'table_header': '| 分类 | 项目数 | 简介 |\n| --- | ---: | --- |',
        'catalog_note': (
            '按分类的完整项目列表见 [CATALOG.md](CATALOG.md)（英文）：截至 {date} 共 **{total} 个项目**，'
            'GitHub 星标总数 **{stars:,}**。'
        ),
        'languages_heading': '语言',
        'languages_intro': '目录提供三种语言版本，并带有本地化路由和 SEO 元数据：',
        'languages_list': (
            '- [English](https://awesome-llm.su/en)\n'
            '- [Русский](https://awesome-llm.su/ru)\n'
            '- [中文](https://awesome-llm.su/zh)'
        ),
        'languages_note': '项目名称和描述来自 GitHub 或提交者，不进行翻译；界面、分类、专题合集和 FAQ 已翻译为三种语言。',
        'machine_heading': '机器可读格式与 LLM 智能体',
        'machine_table': (
            '| 资源 | 用途 |\n'
            '| --- | --- |\n'
            '| [`/llms.txt`](https://awesome-llm.su/llms.txt) | 遵循 llmstxt.org 的目录简要索引 |\n'
            '| [`/llms-full.txt`](https://awesome-llm.su/llms-full.txt) | 所有活跃项目的 Markdown 完整目录 |\n'
            '| [`/catalog.json`](https://awesome-llm.su/catalog.json) | 结构化 JSON 目录 |\n'
            '| [`/sitemap.xml`](https://awesome-llm.su/sitemap.xml) | 所有公开的 RU/EN/ZH 页面，含 hreflang |\n'
            '| [`/feed.xml`](https://awesome-llm.su/feed.xml) | 最新添加项目的 RSS 订阅 |\n'
            '| [`/releases.xml`](https://awesome-llm.su/releases.xml) | 最新发布的 RSS 订阅 |\n'
            '| [`/api/v1`](https://awesome-llm.su/api/v1) | 公开目录 REST API、[OpenAPI 3.1](https://awesome-llm.su/api/v1/openapi.json) 和 [Swagger UI](https://awesome-llm.su/api/docs) |\n'
            '| [`/mcp`](https://awesome-llm.su/mcp) | 面向 LLM 智能体的 MCP 服务器（JSON-RPC） |\n'
            '| [`/widget.js`](https://awesome-llm.su/widget.js) | 可嵌入第三方网站的“热门分类项目”小组件 |\n'
            '| [`/robots.txt`](https://awesome-llm.su/robots.txt) | 爬虫策略；明确允许 AI 智能体 |'
        ),
        'license_heading': '许可证',
        'license_text': (
            '目录文本与结构采用 [MIT](LICENSE) 许可证。目录中各项目的名称、描述、标识和许可证归其作者所有；'
            '本目录是独立的社区精选列表。'
        ),
    },
}


def render_catalog(
    categories: list[dict],
    projects_by_category: dict[str, list[dict]],
    total: int,
    stars: int,
    date: str,
) -> str:
    lines = [
        '# Awesome LLM Projects Catalog',
        '',
        f'Complete list of active projects in the [awesome-llm.su](https://awesome-llm.su) catalog as of {date}: '
        f'**{total} projects** in **{len(categories)} categories**, with **{stars:,}** GitHub stars in total.',
        '',
        'Projects are grouped by category: featured projects first, then by stars (featured projects are marked Featured). '
        'Descriptions, stars, licenses, and releases come from GitHub and are updated automatically; '
        'up-to-date data is always available on the website.',
        '',
        '- [Home page](https://awesome-llm.su/en)',
        '- [Topic collections](https://awesome-llm.su/en/collections)',
        '- [Latest releases](https://awesome-llm.su/en/releases) · [RSS](https://awesome-llm.su/releases.xml)',
        '- [Recently added](https://awesome-llm.su/en/recent)',
        '- [Machine-readable formats](https://awesome-llm.su/llms.txt): `/llms.txt`, `/llms-full.txt`, `/catalog.json`, `/sitemap.xml`',
        '- [REST API and documentation](https://awesome-llm.su/en/api): `/api/v1`, [Swagger UI](https://awesome-llm.su/api/docs), [OpenAPI](https://awesome-llm.su/api/v1/openapi.json)',
        '- Other languages: [Русский](README.ru.md) · [中文](README.zh.md)',
    ]

    for index, category in enumerate(categories):
        slug = category['slug']
        items = projects_by_category[slug]
        ru_url = category_url(category, 'ru')
        en_url = category_url(category, 'en')
        zh_url = category_url(category, 'zh')

        lines.append('')
        if index > 0:
            lines.append('')
        lines.append(f"## {localized(category, 'names', 'en')} ({len(items)})")
        lines.append('')
        lines.append(f'[Category on the website]({en_url}) · [EN]({en_url}) · [RU]({ru_url}) · [中文]({zh_url})')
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
            lines.append(f'  {description} · [catalog page]({project_url(project, "en")})')

    return '\n'.join(lines) + '\n'


def render_readme(
    categories: list[dict],
    projects_by_category: dict[str, list[dict]],
    total: int,
    stars: int,
    date: str,
    locale: str = DEFAULT_LOCALE,
) -> str:
    texts = README_TEXTS[locale]
    rows = []
    for category in categories:
        slug = category['slug']
        count = len(projects_by_category[slug])
        url = category_url(category, locale)
        description = localized(category, 'descriptions', locale).replace('|', '\\|')
        name = localized(category, 'names', locale).replace('|', '\\|')
        rows.append(f'| [{name}]({url}) | {count} | {description} |')

    category_count = len(categories)
    og_image = f'https://awesome-llm.su/og/default-{locale}.png?v=2'
    values = {
        'total': total,
        'category_count': category_count,
        'stars': stars,
        'date': date,
    }

    return (
        f'# Awesome LLM Projects\n\n'
        f'{texts["badges"].format(**values)}\n\n'
        f'{texts["live_label"]} [awesome-llm.su](https://awesome-llm.su) · '
        f'[English](https://awesome-llm.su/en) · [Русский](https://awesome-llm.su/ru) · '
        f'[中文](https://awesome-llm.su/zh)\n\n'
        f'{texts["page_languages_label"]} {page_language_switcher()}\n\n'
        f'![Awesome LLM Projects]({og_image})\n\n'
        f'{texts["intro"]}\n\n'
        f'{texts["repo_note"]}\n\n'
        f'## {texts["about_heading"]}\n\n'
        f'{texts["about_bullets"].format(**values)}\n\n'
        f'## {texts["categories_heading"]}\n\n'
        f'{texts["table_header"]}\n'
        f'{chr(10).join(rows)}\n\n'
        f'{texts["catalog_note"].format(**values)}\n\n'
        f'## {texts["languages_heading"]}\n\n'
        f'{texts["languages_intro"]}\n\n'
        f'{texts["languages_list"]}\n\n'
        f'{texts["languages_note"]}\n\n'
        f'## {texts["machine_heading"]}\n\n'
        f'{texts["machine_table"]}\n\n'
        f'## {texts["license_heading"]}\n\n'
        f'{texts["license_text"]}\n'
    )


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

    for locale in LOCALES:
        readme = render_readme(categories, projects_by_category, total, stars, date, locale)
        (ROOT / README_FILES[locale]).write_text(readme, encoding='utf-8')

    catalog = render_catalog(categories, projects_by_category, total, stars, date)
    llms, llms_full = load_llms_files()

    (ROOT / 'CATALOG.md').write_text(catalog, encoding='utf-8')
    (ROOT / 'llms.txt').write_text(llms, encoding='utf-8')
    (ROOT / 'llms-full.txt').write_text(llms_full, encoding='utf-8')
    print(
        f'Updated {", ".join(README_FILES.values())}, CATALOG.md, llms.txt and llms-full.txt: '
        f'{total} projects, {len(categories)} categories, {stars} stars, {date}'
    )
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(f'ERROR: {error}', file=sys.stderr)
        sys.exit(1)
