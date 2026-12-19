# THEUGRY — `<BOSS_NAME>` (Boss Production Template)

Шаблон репозитория для быстрого и точного создания 3D-боссов THEUGRY в **Blockbench 5+ / GeckoLib 4.9.6** (Minecraft 1.21.1, NeoForge 21.1.268, Java 21) с помощью AI-агентов.

## Быстрый старт для нового босса
1. Скопируйте шаблон в новый репозиторий `theugry-<boss-id>` и замените `<BOSS_NAME>` / `<boss_id>` в документах.
2. Положите оригинальные референсы в `art/references/` (`turnaround.webp`, `portrait.webp`, `detail-callouts.webp`, `rig-angles.webp`, `expressions.webp`, орбиталы/состояния) и зафиксируйте их в `art/references/README.md`.
3. Заполните `docs/BOSS_DESIGN.md`, `docs/ABILITIES.md` и `art/ASSET_PLAN.md`.
4. Работайте по 3-проходному пайплайну из [AGENTS.md](AGENTS.md) и глобального скила `minecraft-boss-blockbench`, используя готовые инструменты в [tools/blockbench/README.md](tools/blockbench/README.md).

## Структура
- `docs/` — дизайн, способности, тайминги и журнал решений.
- `art/references/` — неизменяемые оригинальные концепт-арты.
- `art/workbench/v0.N/` — иммутабельные итерации `.bbmodel`, текстур, `masks/`, `RIG.md` и `review/` рендеров.
- `art/exports/` — провалидированные игровые ассеты GeckoLib (`.geo.json`, `.animation.json`, `textures/`, `vfx/`).
- `tools/blockbench/` — 4 готовых скрипта для ускорения сборки, рендер-аудита 1:1, проверки масок и коллизий.
