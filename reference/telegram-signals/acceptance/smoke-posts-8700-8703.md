# The four smoke posts, ready to copy

For the order-based live comparison (`live_vs_export.py --as-sequence 8700-8703`). Post them in «Mozart Analyst Test» as **new** messages — copy the text and attach the photo file — not as forwards: a forward drops the reply links, and post ④ is read through its reply to ③.

Post in this order; wait for each to send before the next:

## 1. Export message 8700
Photo: `photos/photo_5759@05-01-2026_20-21-32.jpg` (80 KB, in the export under `reference/telegram-signals/ChatExport_2026-11-02_sample/`)

```
📌 1000PEPE / USDT - 1D

Отложка

#1000pepe_l_25
```

## 2. Export message 8701 — as a **reply to post 1** (export reply to 8700)
Photo: `photos/photo_5760@08-01-2026_13-04-23.jpg` (96 KB, in the export under `reference/telegram-signals/ChatExport_2026-11-02_sample/`)

```
#1000pepe_l_25 - поменял отложку
```

## 3. Export message 8702

```
#btc_l_22 - по 97000$ закрыл 2/3 позы

На остаток тейк на 103890$

Стоп в БУ
```

## 4. Export message 8703 — as a **reply to post 3** (export reply to 8702)

```
БУ на 86230 имеется ввиду
```

After the four are in the channel, answer the card «Posted»: the run is `analyst live --from-backlog --limit 4`, then the checker; the four cases covered are A01, B01, E01 and E02.
