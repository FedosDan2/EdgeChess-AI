# Развёртывание EdgeChess

В `artifacts/` два самостоятельных офлайн-комплекта:

- `edgechess-firefly-int8.tar.gz` — основной, RKNN INT8.
- `edgechess-firefly-fp16.tar.gz` — резервный, RKNN FP16.

Рядом с каждым архивом — SHA256. Каждый содержит Python 3.10 ARM64,
зависимости, одну RKNN-модель, готовый веб-интерфейс, Stockfish 12 и Piper.
Нужны Firefly RK3588(S), Linux ARM64 с glibc ≥ 2.31, драйвер NPU и ALSA/aplay.
Conda и интернет на плате для установки приложения не нужны.

## Установка

Перенести выбранный архив и `.sha256` в разрешённую папку на плате.

```bash
cd /home/firefly/EDGE/24942/EDGECHESS
sha256sum -c edgechess-firefly-int8.tar.gz.sha256
mkdir release-int8
tar -xzf edgechess-firefly-int8.tar.gz -C release-int8
cd release-int8
```

Для FP16 заменить `int8` на `fp16` в именах архива и каталога.

## Когда будешь готов запускать

```bash
bash edgechess.sh check         # проверяет файлы, запускает NPU, Stockfish и синтез
bash edgechess.sh check --audio # дополнительно проигрывает звук на Firefly
bash edgechess.sh start
bash edgechess.sh status
```

На своём компьютере оставить работающим туннель:
```bash
ssh -N -L 18000:127.0.0.1:8000 firefly@10.78.54.48
```
Открыть **http://127.0.0.1:18000**.
Остановка: `bash edgechess.sh stop`. Лог: `web-ui.log`.
Точность выбирается по архиву; не переключать UI на неустановленный backend.

При подготовке архивов приложение на Firefly не запускается.
Проверка конвертации выполняется локально в симуляторе и не является mAP,
NPU-бенчмарком или подтверждением физической слышимости.

Полная инструкция и команды пересборки: [docs/firefly.md](docs/firefly.md).
Этот `START_HERE.md` остаётся только в репозитории и в архивы не включается.
