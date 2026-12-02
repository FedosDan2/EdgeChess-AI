# Пересборка RKNN INT8 — 2 декабря 2026

Модель: `chess3d_m`, YOLOv8m, веса `CV_3D/weights/best_new_scratch.pt`.
Использован RKNN Toolkit2 2.3.2, платформа `rk3588`, алгоритм `normal`.
Переобучение весов не выполнялось.

## Данные и процедура

Сгенерированы 160 уникальных легальных позиций × 2 ракурса, 640×640,
seed `20261202`, классические/узкие фигуры, разные материалы, освещение и ракурсы.
Разделение 80/10/10 — по позиции. Выбраны 128 кадров из train для калибровки
и 32 кадра из test для численной проверки. Проверено отсутствие совпадающих
пикселей между калибровочной и тестовой выборками.

Данные: `data/int8-calibration-20261202/`.
Список выбранных кадров: `convert/data/synthetic3d/manifest.json`.
Калибровочные кадры и контрольные суммы:
`convert/data/synthetic3d/calibration_manifest.json`.

Калибровка использует тот же RGB letterbox 640×640, фон 114, uint8 NHWC,
что и runtime. Нормализация `/255` выполняется внутри RKNN.

## Результаты INT8

Сопоставление с PyTorch при confidence ≥ 0.25 и IoU ≥ 0.9:

| Показатель | Значение |
|---|---:|
| Проверочных кадров | 32 |
| Детекций PyTorch | 950 |
| Детекций INT8 | 961 |
| Совпавших детекций | 926 |
| Agreement recall | 97,4737% |
| Agreement precision | 96,3580% |
| Размер RKNN | 28 057 446 байт |
| Порог precision и recall | ≥95%, пройден |

SHA256 INT8:
`3e3847edd1cd1ef6d7f1cbbd0b089d349f515324b9c3769deb42b8aa16c6fdb5`.

SHA256 split-head ONNX:
`60cee34d996828ac14f9bf7e7d904ecc0245d711ac983e14a3a56ea61e30945b`.

Полный отчёт: `convert/artifacts/chess3d_m/rknn_int8/comparison.json`.
Краткий отчёт также находится внутри INT8-архива рядом с `model.rknn`.
ONNX и split-head ONNX прошли сравнение с PyTorch на всех 32 кадрах;
preprocessing и NMS дополнительно сверены с Ultralytics.

## Резервный FP16

На тех же 32 кадрах совпали все 950 детекций при IoU ≥ 0.9:
agreement precision = recall = 100%. Размер RKNN — 54 081 867 байт.
SHA256: `ccc38ca96c9cd6315ee7db2118079dbc5c6ad835b783c248edbb883bb9732616`.
Полный отчёт: `convert/artifacts/chess3d_m/rknn_fp16/comparison.json`.

Это **согласованность конвертации, не ground-truth mAP**, не процент правильно
распознанных позиций и не измерение FPS. Синтетическая сцена совпадает с доменом
виртуального интерфейса и не доказывает качество на фотографиях настоящих шахмат.
На Firefly в рамках этой пересборки ничего не запускалось.

## Воспроизведение

```bash
cd web/frontend
npm run dataset -- --output ../../data/int8-calibration-20261202 \
  --positions 160 --views 2 --size 640 --seed 20261202
cd ../../convert
.venv/bin/python 01_download_samples.py --model chess3d_m \
  --export ../data/int8-calibration-20261202 --calibration-count 128 --test-count 32
.venv/bin/python 02_export_and_check.py --model chess3d_m --threads 4
.venv/bin/python 03_prepare_calibration.py --model chess3d_m
.venv/bin/python 04_build_rknn.py --model chess3d_m --precision int8 --algorithm normal
.venv/bin/python 04_build_rknn.py --model chess3d_m --precision fp16
.venv/bin/python 06_check_postprocessing.py --model chess3d_m
```

Для повторной генерации указать новый выходной каталог: существующий не перезаписывается.
Команды сборки архивов приведены в [firefly.md](firefly.md).
