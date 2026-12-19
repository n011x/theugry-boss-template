# Blockbench Tools (THEUGRY Boss Template)

Пять готовых скриптов без внешних зависимостей для ускорения сборки, отрисовки и проверки боссов:

1. **[tangential_ribbon.js](tangential_ribbon.js)** *(Проход 1)* — хелпер `buildTangentialRibbon(...)` на базе `THREE.Matrix4` → `Euler(ZYX)`. Поворачивает каждую грань юбки, плаща, волос или кольца строго по касательной к телу (ноль «гармошки» в 3/4 с первого прохода).
2. **[texture_atlas_kit.py](texture_atlas_kit.py)** *(Проход 2)* — pure-Python набор для 512×512 RGBA pixel-art отрисовки (`AtlasCanvas`: запечённый цилиндрический AO, бинарный растворяющийся подол) и `MaskPack` (автоматически запрещает пересечения между каналами `masks/*.png` и собирает точные сводные `*_emissive.png`, `*_core_emissive.png`, `*_rage_emissive.png`).
3. **[capture_review_pack.js](capture_review_pack.js)** *(Проход 1–3)* — снимает в открытом Blockbench ортографические `front`, `side`, `back`, `angle` (3/4), крупные планы `face`, `face_34`, `core` и автоматически склеивает 1:1 листы сравнения с `art/references/portrait.webp` и `turnaround.webp`.
   - Запуск в Blockbench MCP (`risky_eval`): задайте `globalThis.REVIEW_OUT` (папка вывода) и `globalThis.REF_DIR` (папка `art/references`), затем `eval(require("fs").readFileSync("<path>/capture_review_pack.js", "utf8"))`.
4. **[verify_masks.py](verify_masks.py)** *(Проход 2)* — за 1 секунду проверяет все маски свечения (`masks/*.png` + сводные `*_emissive.png`): размер 512×512 RGBA, отсутствие пересечений между каналами, точное совпадение суммы пикселей со сводными масками и идентичность `core.png`.
   - Запуск: `python3 tools/blockbench/verify_masks.py <path/to/art/workbench/v0.N>`
5. **[sweep_clearance.js](sweep_clearance.js)** *(Проход 2–3)* — проверяет 72 шага вращения орбиталов (шаг 5°) и 5 контрольных точек (`0/25/50/75/100%`) базовых анимаций на предмет AABB-пересечений между кольцами/орбиталами, волосами и телом, затем возвращает сцену в исходную позу.
   - Запуск в Blockbench MCP (`risky_eval`): `eval(require("fs").readFileSync("<path>/sweep_clearance.js", "utf8"))`.
