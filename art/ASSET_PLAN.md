# Арт-план — `<BOSS_NAME>`

## 1. Обязательные референсы в `art/references/`
- [ ] `turnaround.webp` (Front / Side / Back в одном масштабе, A-pose)
- [ ] `portrait.webp` и `expressions.webp`
- [ ] `detail-callouts.webp` и `rig-angles.webp`
- [ ] Листы орбиталов / оружия / состояний (ярость, фазы) / VFX breakdowns

## 2. Контракт модели и текстур
- Формат: `geckolib_model` (`Entity`), только кубоиды, целевой бюджет **380–520 кубоидов**.
- Атлас: **512×512 RGBA** (бинарная прозрачность базы + запечённый AO).
- Независимые непересекающиеся маски в `masks/*.png`: `eyes`, `core`, `body_runes`, `palms`, `<ornaments>`, `hem` + сводные `emissive.png`, `core_emissive.png`, `rage_emissive.png`.

## 3. Контракт костей и клипов
- **Обязательные корневые кости:** `root`, `pelvis`, `torso`, `neck`, `head`, `arm_l/r`, `forearm_l/r`, `hand_l/r`, `thigh_l/r`, `shin_l/r`, `foot_l/r`.
- **Точки привязки (non-colliding):** `gaze_origin`, `vfx_origin`, `palm_l/r`, `claw_l/r` (или точки оружия/заклинаний).
- **Основные клипы (20 TPS):** `idle_float` / `idle`, `move`, `alert`, `appear`, `stagger`, `defeat`, `despawn`, `phase_transition`.
- **Боевые клипы:** строго по таблице в `docs/ABILITIES.md` (`*_windup`, `*_active`, `*_recovery`).
