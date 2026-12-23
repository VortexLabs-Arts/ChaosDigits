# -*- coding: utf-8 -*-
import re

MODELES = {
    "fr": """
{0} mesures : min {1} ns, max {2} ns, moy {3} ns
{0} collisions sur {1} incréments ({2} ms)
{0} cadres sur {1} threads ; GC : {2} objets suivis, collecte en {3} µs
dérive time/perf max {0} ns sur {1} ms
{0} positions sur 5 s, {1} px parcourus
souris immobile (état passif : position actuelle)
{0} éléments dans le dossier Temp
{0} variables, {1} caractères
16 écritures forcées : min {0} µs, max {1} µs
{0} changements de contexte, {1} interruptions, {2} processus créés
{0} lignes d'interruptions, {1} au total
RAM disponible {0} Mo sur {1} Mo
{0} fautes de page ({1} majeures)
charge {0} / {1} / {2}, {3} tâches
allumé depuis {0} j {1} h {2} min
{0} périphériques bloc, {1} lectures, {2} écritures
{0} interfaces : reçu {1} o, envoyé {2} o, perdus {3} reçus / {4} envoyés, erreurs {5} / {6}
IP locale détectée, {0} entrées ARP
IP locale inconnue, {0} entrées ARP
{0} bits d'entropie disponibles dans le noyau
{0} processeurs, {1} ms d'exécution cumulée
pression sur 10 s : {0}
batterie {0} % ({1})
secteur branché
secteur débranché
{0} valeurs d'alimentation
{0} périphériques USB
Modèle: {0}
Carte mère: {0}
Version BIOS: {0}
{0} fréquences de cœurs
{0} interruptions cumulées, {1} DPC
{0} événements au total, {1} derniers lus
RAM libre {0} Mo ({1} % utilisée)
RAM indisponible
batterie n/a (PC fixe ?)
batterie {0} %
batterie indisponible
disque C: libre {0} octets
disque indisponible
{0} processus, {1} threads, {2} handles
{0} fautes (ce programme)
{0} fautes (système)
session {0} (console {1}), {2} adresses Python lues
fréquence {0} MHz, pas minimal {1} ticks
{0} fenêtres visibles (position + taille)
31 couleurs système
fond d'écran : image de {0} Ko
fond d'écran : couleur unie
thème applis lu
thème système lu
accent lu
{0} pixels sous le curseur, ombre curseur oui, opacité fenêtre {1}/255
{0} pixels sous le curseur, ombre curseur non, opacité fenêtre {1}/255
{0} pixels lus (ex. RGB{1})
luminosité {0} %
Verr Maj {0}, Verr Num {1}, inactif depuis {2} ms, {3} frappes récentes
précision (accélération) {0}, vitesse {1}/20, molette {2} lignes/cran, {3} boutons
{0} échantillons, bruit RMS {1} (son non conservé)
volume G {0} % / D {1} %
séquence n°{0}, {1} formats (texte {2}, image {3}, fichiers {4})
reçu {0} o, envoyé {1} o, activité 60 ms : {2} o ↓ / {3} o ↑
erreurs {0}↓/{1}↑, perdus {2}↓/{3}↑, file {4}
position de la souris inconnue sans fenêtre ouverte
format de {0} inattendu
aucune interruption listée
aucun disque listé
aucune interface réseau
aucun processeur listé
informations de pression (PSI) indisponibles
aucune sonde thermique lisible
aucune batterie ni alimentation déclarée
aucun périphérique USB visible
aucune information matérielle
{0} a échoué
{0} code {1}
Windows requis
PowerShell n'a rien renvoyé
PowerShell non démarré
donnée indisponible sur ce PC
aucune sonde
journal System inaccessible
lecture du journal refusée
rien de lisible
aucune mesure de fautes de page
aucune fenêtre visible
winreg indisponible
aucun pixel lisible
aucun micro
le micro n'a rien renvoyé
silence total (micro absent ou bloqué par la confidentialité Windows)
table réseau vide
table ARP vide
""",
    "en": """
{0} samples: min {1} ns, max {2} ns, avg {3} ns
{0} collisions in {1} increments ({2} ms)
{0} frames in {1} threads; GC: {2} tracked objects, collected in {3} µs
time/perf drift max {0} ns over {1} ms
{0} positions in 5 s, {1} px travelled
mouse not moving (passive: current position)
{0} items in the Temp folder
{0} variables, {1} characters
16 forced writes: min {0} µs, max {1} µs
{0} context switches, {1} interrupts, {2} processes created
{0} interrupt lines, {1} in total
{0} MB of RAM available out of {1} MB
{0} page faults ({1} major)
load {0} / {1} / {2}, {3} tasks
up for {0} d {1} h {2} min
{0} block devices, {1} reads, {2} writes
{0} interfaces: received {1} B, sent {2} B, dropped {3} in / {4} out, errors {5} / {6}
local IP found, {0} ARP entries
local IP unknown, {0} ARP entries
{0} bits of entropy available in the kernel
{0} processors, {1} ms of total run time
pressure over 10 s: {0}
battery {0}% ({1})
mains plugged in
mains unplugged
{0} power values
{0} USB devices
Model: {0}
Motherboard: {0}
BIOS version: {0}
{0} core frequencies
{0} interrupts so far, {1} DPCs
{0} events in total, last {1} read
{0} MB of RAM free ({1}% used)
RAM unavailable
battery n/a (desktop PC?)
battery {0}%
battery unavailable
drive C: {0} bytes free
drive unavailable
{0} processes, {1} threads, {2} handles
{0} faults (this program)
{0} faults (system)
session {0} (console {1}), {2} Python addresses read
frequency {0} MHz, smallest step {1} ticks
{0} visible windows (position + size)
31 system colors
wallpaper: {0} KB image
wallpaper: solid color
app theme read
system theme read
accent read
{0} pixels under the cursor, cursor shadow on, window opacity {1}/255
{0} pixels under the cursor, cursor shadow off, window opacity {1}/255
{0} pixels read (e.g. RGB{1})
brightness {0}%
Caps Lock {0}, Num Lock {1}, idle for {2} ms, {3} recent keystrokes
precision (acceleration) {0}, speed {1}/20, wheel {2} lines/notch, {3} buttons
{0} samples, RMS noise {1} (sound not kept)
volume L {0}% / R {1}%
sequence no. {0}, {1} formats (text {2}, image {3}, files {4})
received {0} B, sent {1} B, 60 ms activity: {2} B ↓ / {3} B ↑
errors {0}↓/{1}↑, dropped {2}↓/{3}↑, queue {4}
mouse position unknown without an open window
unexpected format of {0}
no interrupt listed
no drive listed
no network interface
no processor listed
pressure information (PSI) unavailable
no readable temperature sensor
no battery or power supply reported
no USB device visible
no hardware information
{0} failed
{0} code {1}
Windows required
PowerShell returned nothing
PowerShell not started
not available on this PC
no sensor
System log not accessible
reading the log was refused
nothing readable
no page fault measurement
no visible window
winreg unavailable
no readable pixel
no microphone
the microphone returned nothing
total silence (no microphone, or blocked by Windows privacy settings)
empty network table
empty ARP table
""",
    "de": """
{0} Messungen: min. {1} ns, max. {2} ns, Mittel {3} ns
{0} Kollisionen bei {1} Inkrementen ({2} ms)
{0} Frames in {1} Threads; GC: {2} verfolgte Objekte, Bereinigung in {3} µs
Abweichung time/perf max. {0} ns in {1} ms
{0} Positionen in 5 s, {1} px zurückgelegt
Maus bewegt sich nicht (passiv: aktuelle Position)
{0} Elemente im Temp-Ordner
{0} Variablen, {1} Zeichen
16 erzwungene Schreibvorgänge: min. {0} µs, max. {1} µs
{0} Kontextwechsel, {1} Interrupts, {2} erzeugte Prozesse
{0} Interrupt-Zeilen, {1} insgesamt
{0} MB RAM verfügbar von {1} MB
{0} Seitenfehler ({1} schwere)
Last {0} / {1} / {2}, {3} Tasks
eingeschaltet seit {0} T {1} Std {2} Min
{0} Blockgeräte, {1} Lesevorgänge, {2} Schreibvorgänge
{0} Schnittstellen: empfangen {1} B, gesendet {2} B, verworfen {3} ein / {4} aus, Fehler {5} / {6}
lokale IP erkannt, {0} ARP-Einträge
lokale IP unbekannt, {0} ARP-Einträge
{0} Bit Entropie im Kernel verfügbar
{0} Prozessoren, {1} ms Gesamtlaufzeit
Auslastungsdruck über 10 s: {0}
Akku {0} % ({1})
Netzteil angeschlossen
Netzteil nicht angeschlossen
{0} Stromversorgungswerte
{0} USB-Geräte
Modell: {0}
Hauptplatine: {0}
BIOS-Version: {0}
{0} Kernfrequenzen
{0} Interrupts bisher, {1} DPCs
{0} Ereignisse insgesamt, letzte {1} gelesen
{0} MB RAM frei ({1} % belegt)
RAM nicht verfügbar
Akku n. v. (Desktop-PC?)
Akku {0} %
Akku nicht verfügbar
Laufwerk C: {0} Bytes frei
Laufwerk nicht verfügbar
{0} Prozesse, {1} Threads, {2} Handles
{0} Fehler (dieses Programm)
{0} Fehler (System)
Sitzung {0} (Konsole {1}), {2} Python-Adressen gelesen
Frequenz {0} MHz, kleinster Schritt {1} Ticks
{0} sichtbare Fenster (Position + Größe)
31 Systemfarben
Hintergrund: Bild mit {0} KB
Hintergrund: einfarbig
App-Design gelesen
Systemdesign gelesen
Akzentfarbe gelesen
{0} Pixel unter dem Zeiger, Zeigerschatten ein, Fensterdeckkraft {1}/255
{0} Pixel unter dem Zeiger, Zeigerschatten aus, Fensterdeckkraft {1}/255
{0} Pixel gelesen (z. B. RGB{1})
Helligkeit {0} %
Feststelltaste {0}, Num-Taste {1}, inaktiv seit {2} ms, {3} letzte Anschläge
Präzision (Beschleunigung) {0}, Tempo {1}/20, Rad {2} Zeilen/Raste, {3} Tasten
{0} Abtastwerte, RMS-Rauschen {1} (Ton nicht gespeichert)
Lautstärke L {0} % / R {1} %
Sequenz Nr. {0}, {1} Formate (Text {2}, Bild {3}, Dateien {4})
empfangen {0} B, gesendet {1} B, Aktivität 60 ms: {2} B ↓ / {3} B ↑
Fehler {0}↓/{1}↑, verworfen {2}↓/{3}↑, Warteschlange {4}
Mausposition ohne offenes Fenster unbekannt
unerwartetes Format von {0}
kein Interrupt aufgeführt
kein Laufwerk aufgeführt
keine Netzwerkschnittstelle
kein Prozessor aufgeführt
Druckinformationen (PSI) nicht verfügbar
kein lesbarer Temperatursensor
kein Akku und keine Stromversorgung gemeldet
kein USB-Gerät sichtbar
keine Hardware-Informationen
{0} fehlgeschlagen
{0} Code {1}
Windows erforderlich
PowerShell hat nichts zurückgegeben
PowerShell nicht gestartet
auf diesem PC nicht verfügbar
kein Sensor
Systemprotokoll nicht zugänglich
Lesen des Protokolls verweigert
nichts lesbar
keine Seitenfehler-Messung
kein sichtbares Fenster
winreg nicht verfügbar
kein lesbares Pixel
kein Mikrofon
das Mikrofon hat nichts geliefert
völlige Stille (kein Mikrofon oder durch Windows-Datenschutz blockiert)
leere Netzwerktabelle
leere ARP-Tabelle
""",
    "ar": """
{0} قياس: الأدنى {1} ns، الأقصى {2} ns، المتوسط {3} ns
{0} تصادم في {1} زيادة ({2} ms)
{0} إطار في {1} خيط؛ GC: {2} كائن متتبَّع، الجمع في {3} µs
أقصى انحراف time/perf هو {0} ns خلال {1} ms
{0} موضع في 5 ثوانٍ، المسافة {1} px
الفأرة ثابتة (وضع سلبي: الموضع الحالي)
{0} عنصر في مجلد Temp
{0} متغير، {1} حرف
16 كتابة قسرية: الأدنى {0} µs، الأقصى {1} µs
{0} تبديل سياق، {1} مقاطعة، {2} عملية منشأة
{0} سطر مقاطعات، المجموع {1}
الذاكرة المتاحة {0} MB من {1} MB
{0} خطأ صفحة ({1} كبير)
الحمل {0} / {1} / {2}، {3} مهمة
يعمل منذ {0} يوم {1} ساعة {2} دقيقة
{0} جهاز كتل، {1} قراءة، {2} كتابة
{0} واجهة: مستلَم {1} B، مرسَل {2} B، مفقود {3} وارد / {4} صادر، أخطاء {5} / {6}
تم العثور على IP المحلي، {0} مدخل ARP
IP المحلي غير معروف، {0} مدخل ARP
{0} بت من الإنتروبيا متاحة في النواة
{0} معالج، {1} ms من التنفيذ الإجمالي
الضغط خلال 10 ثوانٍ: {0}
البطارية {0}% ({1})
الكهرباء موصولة
الكهرباء مفصولة
{0} قيمة طاقة
{0} جهاز USB
الطراز: {0}
اللوحة الأم: {0}
إصدار BIOS: {0}
{0} تردد أنوية
{0} مقاطعة حتى الآن، {1} DPC
{0} حدث إجمالاً، قُرئ آخر {1}
ذاكرة حرة {0} MB ({1}% مستخدمة)
الذاكرة غير متاحة
البطارية غير متوفرة (حاسوب مكتبي؟)
البطارية {0}%
البطارية غير متاحة
القرص C: {0} بايت حرة
القرص غير متاح
{0} عملية، {1} خيط، {2} مقبض
{0} خطأ (هذا البرنامج)
{0} خطأ (النظام)
الجلسة {0} (وحدة التحكم {1})، قُرئ {2} عنوان Python
التردد {0} MHz، أصغر خطوة {1} نبضة
{0} نافذة مرئية (الموضع + الحجم)
31 لون نظام
الخلفية: صورة بحجم {0} KB
الخلفية: لون واحد
قُرئت سمة التطبيقات
قُرئت سمة النظام
قُرئ لون التمييز
{0} بكسل تحت المؤشر، ظل المؤشر مفعّل، عتامة النافذة {1}/255
{0} بكسل تحت المؤشر، ظل المؤشر معطّل، عتامة النافذة {1}/255
قُرئ {0} بكسل (مثل RGB{1})
السطوع {0}%
Caps Lock {0}، Num Lock {1}، خمول منذ {2} ms، {3} ضغطة حديثة
الدقة (التسارع) {0}، السرعة {1}/20، العجلة {2} أسطر/درجة، {3} أزرار
{0} عينة، ضوضاء RMS {1} (الصوت لا يُحفظ)
الصوت يسار {0}% / يمين {1}%
التسلسل رقم {0}، {1} تنسيق (نص {2}، صورة {3}، ملفات {4})
مستلَم {0} B، مرسَل {1} B، نشاط 60 ms: ‏{2} B ↓ / {3} B ↑
أخطاء {0}↓/{1}↑، مفقود {2}↓/{3}↑، الطابور {4}
موضع الفأرة غير معروف بدون نافذة مفتوحة
تنسيق غير متوقع في {0}
لا توجد مقاطعات مدرجة
لا يوجد قرص مدرج
لا توجد واجهة شبكة
لا يوجد معالج مدرج
معلومات الضغط (PSI) غير متاحة
لا يوجد مستشعر حرارة قابل للقراءة
لا توجد بطارية أو مصدر طاقة معلن
لا يوجد جهاز USB مرئي
لا توجد معلومات عن العتاد
فشل {0}
{0} الرمز {1}
يتطلب Windows
لم يُرجع PowerShell شيئاً
لم يبدأ PowerShell
غير متاح على هذا الحاسوب
لا يوجد مستشعر
سجل النظام غير قابل للوصول
رُفضت قراءة السجل
لا شيء قابل للقراءة
لا يوجد قياس لأخطاء الصفحات
لا توجد نافذة مرئية
winreg غير متاح
لا يوجد بكسل قابل للقراءة
لا يوجد ميكروفون
لم يُرجع الميكروفون شيئاً
صمت تام (لا ميكروفون أو محظور بخصوصية Windows)
جدول الشبكة فارغ
جدول ARP فارغ
""",
    "ja": """
{0} 回測定：最小 {1} ns、最大 {2} ns、平均 {3} ns
{1} 回の加算で衝突 {0} 回（{2} ms）
{1} スレッドに {0} フレーム；GC：追跡中 {2} 個、回収 {3} µs
time/perf のずれ 最大 {0} ns（{1} ms 間）
5 秒間に {0} か所、移動 {1} px
マウスは静止中（受動：現在の位置）
Temp フォルダーに {0} 項目
変数 {0} 個、{1} 文字
強制書き込み 16 回：最小 {0} µs、最大 {1} µs
コンテキスト切替 {0} 回、割り込み {1} 回、作成プロセス {2} 個
割り込み {0} 行、合計 {1}
空き RAM {0} MB / {1} MB
ページフォールト {0} 回（重大 {1} 回）
負荷 {0} / {1} / {2}、タスク {3} 個
稼働時間 {0} 日 {1} 時間 {2} 分
ブロックデバイス {0} 台、読み取り {1} 回、書き込み {2} 回
{0} インターフェース：受信 {1} B、送信 {2} B、破棄 受信 {3} / 送信 {4}、エラー {5} / {6}
ローカル IP 検出、ARP {0} 件
ローカル IP 不明、ARP {0} 件
カーネルの利用可能エントロピー {0} ビット
プロセッサー {0} 個、累計実行 {1} ms
10 秒間の負荷圧力：{0}
バッテリー {0}%（{1}）
電源接続中
電源未接続
電源の値 {0} 個
USB デバイス {0} 台
モデル：{0}
マザーボード：{0}
BIOS バージョン：{0}
コア周波数 {0} 個
累計割り込み {0} 回、DPC {1} 回
イベント合計 {0} 件、最新 {1} 件を読み取り
空き RAM {0} MB（使用率 {1}%）
RAM は取得不可
バッテリーなし（デスクトップ PC？）
バッテリー {0}%
バッテリーは取得不可
ドライブ C: 空き {0} バイト
ドライブは取得不可
プロセス {0}、スレッド {1}、ハンドル {2}
フォールト {0} 回（このプログラム）
フォールト {0} 回（システム）
セッション {0}（コンソール {1}）、Python アドレス {2} 個を読み取り
周波数 {0} MHz、最小刻み {1} ティック
表示中のウィンドウ {0} 個（位置とサイズ）
システムカラー 31 色
壁紙：{0} KB の画像
壁紙：単色
アプリのテーマ取得
システムのテーマ取得
アクセント取得
カーソル下 {0} ピクセル、カーソルの影 あり、ウィンドウ不透明度 {1}/255
カーソル下 {0} ピクセル、カーソルの影 なし、ウィンドウ不透明度 {1}/255
{0} ピクセル読み取り（例 RGB{1}）
明るさ {0}%
Caps Lock {0}、Num Lock {1}、無操作 {2} ms、最近のキー入力 {3} 回
精度（加速）{0}、速度 {1}/20、ホイール {2} 行/目盛、ボタン {3} 個
{0} サンプル、RMS ノイズ {1}（音声は保存しません）
音量 左 {0}% / 右 {1}%
シーケンス番号 {0}、形式 {1} 個（テキスト {2}、画像 {3}、ファイル {4}）
受信 {0} B、送信 {1} B、60 ms の通信：{2} B ↓ / {3} B ↑
エラー {0}↓/{1}↑、破棄 {2}↓/{3}↑、キュー {4}
ウィンドウがないためマウスの位置は不明
{0} の形式が想定外
割り込みの記載なし
ドライブの記載なし
ネットワークインターフェースなし
プロセッサーの記載なし
負荷圧力情報（PSI）は取得不可
読み取れる温度センサーなし
バッテリーも電源も未報告
USB デバイスが見つかりません
ハードウェア情報なし
{0} が失敗
{0} コード {1}
Windows が必要
PowerShell から応答なし
PowerShell は未起動
この PC では取得できません
センサーなし
システムログにアクセス不可
ログの読み取り拒否
読み取れる項目なし
ページフォールトの測定なし
表示中のウィンドウなし
winreg は利用不可
読み取れるピクセルなし
マイクなし
マイクから応答なし
完全な無音（マイクなし、または Windows のプライバシー設定でブロック）
ネットワーク表が空
ARP 表が空
""",
    "zh": """
{0} 次测量：最小 {1} ns，最大 {2} ns，平均 {3} ns
{1} 次递增中有 {0} 次冲突（{2} ms）
{1} 个线程共 {0} 个栈帧；GC：跟踪 {2} 个对象，回收用时 {3} µs
time/perf 最大偏差 {0} ns（{1} ms 内）
5 秒内 {0} 个位置，移动 {1} px
鼠标静止（被动：当前位置）
Temp 文件夹中有 {0} 个项目
{0} 个变量，{1} 个字符
16 次强制写入：最小 {0} µs，最大 {1} µs
{0} 次上下文切换，{1} 次中断，创建 {2} 个进程
{0} 行中断，共 {1} 次
可用内存 {0} MB，共 {1} MB
{0} 次缺页（{1} 次严重）
负载 {0} / {1} / {2}，{3} 个任务
已开机 {0} 天 {1} 小时 {2} 分钟
{0} 个块设备，{1} 次读取，{2} 次写入
{0} 个接口：接收 {1} B，发送 {2} B，丢弃 接收 {3} / 发送 {4}，错误 {5} / {6}
已检测到本地 IP，{0} 条 ARP 记录
本地 IP 未知，{0} 条 ARP 记录
内核可用熵 {0} 位
{0} 个处理器，累计运行 {1} ms
10 秒内的压力：{0}
电池 {0}%（{1}）
已接通电源
未接通电源
{0} 个电源数值
{0} 个 USB 设备
型号：{0}
主板：{0}
BIOS 版本：{0}
{0} 个核心频率
累计 {0} 次中断，{1} 次 DPC
共 {0} 个事件，已读取最近 {1} 个
空闲内存 {0} MB（已用 {1}%）
内存信息不可用
无电池（台式机？）
电池 {0}%
电池信息不可用
磁盘 C: 可用 {0} 字节
磁盘信息不可用
{0} 个进程，{1} 个线程，{2} 个句柄
{0} 次缺页（本程序）
{0} 次缺页（系统）
会话 {0}（控制台 {1}），读取 {2} 个 Python 地址
频率 {0} MHz，最小步长 {1} 刻度
{0} 个可见窗口（位置和大小）
31 种系统颜色
壁纸：{0} KB 图片
壁纸：纯色
已读取应用主题
已读取系统主题
已读取强调色
光标下 {0} 个像素，光标阴影开，窗口不透明度 {1}/255
光标下 {0} 个像素，光标阴影关，窗口不透明度 {1}/255
读取 {0} 个像素（例如 RGB{1}）
亮度 {0}%
Caps Lock {0}，Num Lock {1}，空闲 {2} ms，最近按键 {3} 次
精度（加速）{0}，速度 {1}/20，滚轮 {2} 行/格，{3} 个按键
{0} 个样本，RMS 噪声 {1}（不保存声音）
音量 左 {0}% / 右 {1}%
序列号 {0}，{1} 种格式（文本 {2}，图片 {3}，文件 {4}）
接收 {0} B，发送 {1} B，60 ms 活动：{2} B ↓ / {3} B ↑
错误 {0}↓/{1}↑，丢弃 {2}↓/{3}↑，队列 {4}
没有打开的窗口，鼠标位置未知
{0} 的格式异常
未列出中断
未列出磁盘
没有网络接口
未列出处理器
压力信息（PSI）不可用
没有可读取的温度传感器
未报告电池或电源
没有可见的 USB 设备
没有硬件信息
{0} 失败
{0} 代码 {1}
需要 Windows
PowerShell 没有返回内容
PowerShell 未启动
此电脑上不可用
没有传感器
无法访问系统日志
读取日志被拒绝
没有可读取的内容
没有缺页测量
没有可见窗口
winreg 不可用
没有可读取的像素
没有麦克风
麦克风没有返回内容
完全静音（没有麦克风或被 Windows 隐私设置阻止）
网络表为空
ARP 表为空
""",
    "ko": """
{0}회 측정: 최소 {1} ns, 최대 {2} ns, 평균 {3} ns
증가 {1}회 중 충돌 {0}회 ({2} ms)
스레드 {1}개에 프레임 {0}개; GC: 추적 객체 {2}개, 수집 {3} µs
time/perf 최대 편차 {0} ns ({1} ms 동안)
5초 동안 위치 {0}개, 이동 {1} px
마우스 정지 (수동: 현재 위치)
Temp 폴더에 항목 {0}개
변수 {0}개, 문자 {1}개
강제 쓰기 16회: 최소 {0} µs, 최대 {1} µs
컨텍스트 전환 {0}회, 인터럽트 {1}회, 생성된 프로세스 {2}개
인터럽트 {0}줄, 총 {1}회
사용 가능한 RAM {0} MB / {1} MB
페이지 폴트 {0}회 (주요 {1}회)
부하 {0} / {1} / {2}, 작업 {3}개
켜진 시간 {0}일 {1}시간 {2}분
블록 장치 {0}개, 읽기 {1}회, 쓰기 {2}회
인터페이스 {0}개: 수신 {1} B, 송신 {2} B, 손실 수신 {3} / 송신 {4}, 오류 {5} / {6}
로컬 IP 감지됨, ARP 항목 {0}개
로컬 IP 알 수 없음, ARP 항목 {0}개
커널에서 사용 가능한 엔트로피 {0}비트
프로세서 {0}개, 누적 실행 {1} ms
10초 동안의 압력: {0}
배터리 {0}% ({1})
전원 연결됨
전원 연결 안 됨
전원 값 {0}개
USB 장치 {0}개
모델: {0}
메인보드: {0}
BIOS 버전: {0}
코어 주파수 {0}개
누적 인터럽트 {0}회, DPC {1}회
총 이벤트 {0}개, 최근 {1}개 읽음
남은 RAM {0} MB ({1}% 사용 중)
RAM 정보 없음
배터리 없음 (데스크톱 PC?)
배터리 {0}%
배터리 정보 없음
드라이브 C: 남은 공간 {0}바이트
드라이브 정보 없음
프로세스 {0}개, 스레드 {1}개, 핸들 {2}개
폴트 {0}회 (이 프로그램)
폴트 {0}회 (시스템)
세션 {0} (콘솔 {1}), Python 주소 {2}개 읽음
주파수 {0} MHz, 최소 간격 {1}틱
보이는 창 {0}개 (위치 + 크기)
시스템 색상 31개
배경 화면: {0} KB 이미지
배경 화면: 단색
앱 테마 읽음
시스템 테마 읽음
강조색 읽음
커서 아래 픽셀 {0}개, 커서 그림자 켜짐, 창 불투명도 {1}/255
커서 아래 픽셀 {0}개, 커서 그림자 꺼짐, 창 불투명도 {1}/255
픽셀 {0}개 읽음 (예: RGB{1})
밝기 {0}%
Caps Lock {0}, Num Lock {1}, 유휴 {2} ms, 최근 키 입력 {3}회
정밀도(가속) {0}, 속도 {1}/20, 휠 {2}줄/칸, 버튼 {3}개
샘플 {0}개, RMS 잡음 {1} (소리는 저장 안 함)
음량 왼쪽 {0}% / 오른쪽 {1}%
시퀀스 번호 {0}, 형식 {1}개 (텍스트 {2}, 이미지 {3}, 파일 {4})
수신 {0} B, 송신 {1} B, 60 ms 활동: {2} B ↓ / {3} B ↑
오류 {0}↓/{1}↑, 손실 {2}↓/{3}↑, 대기열 {4}
열린 창이 없어 마우스 위치를 알 수 없음
{0} 형식이 예상과 다름
나열된 인터럽트 없음
나열된 드라이브 없음
네트워크 인터페이스 없음
나열된 프로세서 없음
압력 정보(PSI) 없음
읽을 수 있는 온도 센서 없음
보고된 배터리나 전원 없음
보이는 USB 장치 없음
하드웨어 정보 없음
{0} 실패
{0} 코드 {1}
Windows 필요
PowerShell이 아무것도 반환하지 않음
PowerShell이 시작되지 않음
이 PC에서 사용할 수 없음
센서 없음
시스템 로그에 접근할 수 없음
로그 읽기 거부됨
읽을 수 있는 항목 없음
페이지 폴트 측정값 없음
보이는 창 없음
winreg 사용 불가
읽을 수 있는 픽셀 없음
마이크 없음
마이크가 아무것도 반환하지 않음
완전한 무음 (마이크 없음 또는 Windows 개인정보 설정으로 차단됨)
네트워크 표가 비어 있음
ARP 표가 비어 있음
""",
    "it": """
{0} misure: min {1} ns, max {2} ns, media {3} ns
{0} collisioni su {1} incrementi ({2} ms)
{0} frame in {1} thread; GC: {2} oggetti tracciati, raccolta in {3} µs
deriva time/perf max {0} ns in {1} ms
{0} posizioni in 5 s, {1} px percorsi
mouse fermo (passivo: posizione attuale)
{0} elementi nella cartella Temp
{0} variabili, {1} caratteri
16 scritture forzate: min {0} µs, max {1} µs
{0} cambi di contesto, {1} interrupt, {2} processi creati
{0} righe di interrupt, {1} in totale
RAM disponibile {0} MB su {1} MB
{0} errori di pagina ({1} gravi)
carico {0} / {1} / {2}, {3} attività
acceso da {0} g {1} h {2} min
{0} dispositivi a blocchi, {1} letture, {2} scritture
{0} interfacce: ricevuti {1} B, inviati {2} B, persi {3} in entrata / {4} in uscita, errori {5} / {6}
IP locale rilevato, {0} voci ARP
IP locale sconosciuto, {0} voci ARP
{0} bit di entropia disponibili nel kernel
{0} processori, {1} ms di esecuzione totale
pressione su 10 s: {0}
batteria {0}% ({1})
alimentazione collegata
alimentazione scollegata
{0} valori di alimentazione
{0} dispositivi USB
Modello: {0}
Scheda madre: {0}
Versione BIOS: {0}
{0} frequenze dei core
{0} interrupt finora, {1} DPC
{0} eventi in totale, ultimi {1} letti
RAM libera {0} MB ({1}% in uso)
RAM non disponibile
batteria n/d (PC fisso?)
batteria {0}%
batteria non disponibile
disco C: {0} byte liberi
disco non disponibile
{0} processi, {1} thread, {2} handle
{0} errori (questo programma)
{0} errori (sistema)
sessione {0} (console {1}), {2} indirizzi Python letti
frequenza {0} MHz, passo minimo {1} tick
{0} finestre visibili (posizione + dimensione)
31 colori di sistema
sfondo: immagine di {0} KB
sfondo: tinta unita
tema delle app letto
tema di sistema letto
colore principale letto
{0} pixel sotto il cursore, ombra del cursore sì, opacità finestra {1}/255
{0} pixel sotto il cursore, ombra del cursore no, opacità finestra {1}/255
{0} pixel letti (es. RGB{1})
luminosità {0}%
Bloc Maiusc {0}, Bloc Num {1}, inattivo da {2} ms, {3} tasti recenti
precisione (accelerazione) {0}, velocità {1}/20, rotellina {2} righe/scatto, {3} pulsanti
{0} campioni, rumore RMS {1} (audio non conservato)
volume S {0}% / D {1}%
sequenza n. {0}, {1} formati (testo {2}, immagine {3}, file {4})
ricevuti {0} B, inviati {1} B, attività 60 ms: {2} B ↓ / {3} B ↑
errori {0}↓/{1}↑, persi {2}↓/{3}↑, coda {4}
posizione del mouse sconosciuta senza una finestra aperta
formato di {0} inatteso
nessun interrupt elencato
nessun disco elencato
nessuna interfaccia di rete
nessun processore elencato
informazioni sulla pressione (PSI) non disponibili
nessun sensore di temperatura leggibile
nessuna batteria o alimentazione dichiarata
nessun dispositivo USB visibile
nessuna informazione hardware
{0} non riuscito
{0} codice {1}
serve Windows
PowerShell non ha restituito nulla
PowerShell non avviato
dato non disponibile su questo PC
nessun sensore
registro di sistema non accessibile
lettura del registro rifiutata
nulla di leggibile
nessuna misura degli errori di pagina
nessuna finestra visibile
winreg non disponibile
nessun pixel leggibile
nessun microfono
il microfono non ha restituito nulla
silenzio totale (microfono assente o bloccato dalla privacy di Windows)
tabella di rete vuota
tabella ARP vuota
""",
    "es": """
{0} mediciones: mín. {1} ns, máx. {2} ns, media {3} ns
{0} colisiones en {1} incrementos ({2} ms)
{0} marcos en {1} hilos; GC: {2} objetos seguidos, recogida en {3} µs
deriva time/perf máx. {0} ns en {1} ms
{0} posiciones en 5 s, {1} px recorridos
ratón inmóvil (pasivo: posición actual)
{0} elementos en la carpeta Temp
{0} variables, {1} caracteres
16 escrituras forzadas: mín. {0} µs, máx. {1} µs
{0} cambios de contexto, {1} interrupciones, {2} procesos creados
{0} líneas de interrupciones, {1} en total
RAM disponible {0} MB de {1} MB
{0} fallos de página ({1} graves)
carga {0} / {1} / {2}, {3} tareas
encendido desde hace {0} d {1} h {2} min
{0} dispositivos de bloques, {1} lecturas, {2} escrituras
{0} interfaces: recibido {1} B, enviado {2} B, perdidos {3} de entrada / {4} de salida, errores {5} / {6}
IP local detectada, {0} entradas ARP
IP local desconocida, {0} entradas ARP
{0} bits de entropía disponibles en el núcleo
{0} procesadores, {1} ms de ejecución total
presión en 10 s: {0}
batería {0} % ({1})
corriente conectada
corriente desconectada
{0} valores de alimentación
{0} dispositivos USB
Modelo: {0}
Placa base: {0}
Versión de BIOS: {0}
{0} frecuencias de núcleos
{0} interrupciones acumuladas, {1} DPC
{0} eventos en total, últimos {1} leídos
RAM libre {0} MB ({1} % en uso)
RAM no disponible
batería n/d (¿PC de sobremesa?)
batería {0} %
batería no disponible
disco C: {0} bytes libres
disco no disponible
{0} procesos, {1} hilos, {2} handles
{0} fallos (este programa)
{0} fallos (sistema)
sesión {0} (consola {1}), {2} direcciones de Python leídas
frecuencia {0} MHz, paso mínimo {1} ticks
{0} ventanas visibles (posición + tamaño)
31 colores del sistema
fondo de pantalla: imagen de {0} KB
fondo de pantalla: color liso
tema de aplicaciones leído
tema del sistema leído
color de énfasis leído
{0} píxeles bajo el cursor, sombra del cursor sí, opacidad de ventana {1}/255
{0} píxeles bajo el cursor, sombra del cursor no, opacidad de ventana {1}/255
{0} píxeles leídos (ej. RGB{1})
brillo {0} %
Bloq Mayús {0}, Bloq Num {1}, inactivo desde hace {2} ms, {3} pulsaciones recientes
precisión (aceleración) {0}, velocidad {1}/20, rueda {2} líneas/paso, {3} botones
{0} muestras, ruido RMS {1} (el sonido no se guarda)
volumen I {0} % / D {1} %
secuencia n.º {0}, {1} formatos (texto {2}, imagen {3}, archivos {4})
recibido {0} B, enviado {1} B, actividad 60 ms: {2} B ↓ / {3} B ↑
errores {0}↓/{1}↑, perdidos {2}↓/{3}↑, cola {4}
posición del ratón desconocida sin una ventana abierta
formato inesperado de {0}
ninguna interrupción en la lista
ningún disco en la lista
ninguna interfaz de red
ningún procesador en la lista
información de presión (PSI) no disponible
ningún sensor de temperatura legible
ninguna batería ni alimentación declarada
ningún dispositivo USB visible
ninguna información de hardware
{0} ha fallado
{0} código {1}
se necesita Windows
PowerShell no devolvió nada
PowerShell no iniciado
dato no disponible en este PC
ningún sensor
registro del sistema inaccesible
lectura del registro rechazada
nada legible
ninguna medición de fallos de página
ninguna ventana visible
winreg no disponible
ningún píxel legible
ningún micrófono
el micrófono no devolvió nada
silencio total (sin micrófono o bloqueado por la privacidad de Windows)
tabla de red vacía
tabla ARP vacía
""",
    "hi": """
{0} माप: न्यूनतम {1} ns, अधिकतम {2} ns, औसत {3} ns
{1} वृद्धियों में {0} टकराव ({2} ms)
{1} थ्रेड में {0} फ़्रेम; GC: {2} ऑब्जेक्ट ट्रैक हुए, सफ़ाई {3} µs में
time/perf का अधिकतम अंतर {0} ns ({1} ms में)
5 सेकंड में {0} स्थान, {1} px चला
माउस स्थिर है (निष्क्रिय: मौजूदा स्थान)
Temp फ़ोल्डर में {0} आइटम
{0} वेरिएबल, {1} अक्षर
16 अनिवार्य लेखन: न्यूनतम {0} µs, अधिकतम {1} µs
{0} कॉन्टेक्स्ट स्विच, {1} इंटरप्ट, {2} प्रोसेस बने
इंटरप्ट की {0} पंक्तियाँ, कुल {1}
{1} MB में से {0} MB RAM उपलब्ध
{0} पेज फ़ॉल्ट ({1} बड़े)
लोड {0} / {1} / {2}, {3} कार्य
{0} दिन {1} घंटे {2} मिनट से चालू
{0} ब्लॉक डिवाइस, {1} बार पढ़ा, {2} बार लिखा
{0} इंटरफ़ेस: प्राप्त {1} B, भेजे {2} B, खोए {3} आवक / {4} जावक, त्रुटियाँ {5} / {6}
स्थानीय IP मिला, {0} ARP प्रविष्टियाँ
स्थानीय IP अज्ञात, {0} ARP प्रविष्टियाँ
कर्नेल में {0} बिट एंट्रॉपी उपलब्ध
{0} प्रोसेसर, कुल {1} ms चला
10 सेकंड का दबाव: {0}
बैटरी {0}% ({1})
बिजली जुड़ी है
बिजली नहीं जुड़ी है
बिजली के {0} मान
{0} USB डिवाइस
मॉडल: {0}
मदरबोर्ड: {0}
BIOS संस्करण: {0}
{0} कोर आवृत्तियाँ
अब तक {0} इंटरप्ट, {1} DPC
कुल {0} घटनाएँ, आख़िरी {1} पढ़ी गईं
{0} MB RAM खाली ({1}% उपयोग में)
RAM की जानकारी नहीं
बैटरी नहीं (डेस्कटॉप PC?)
बैटरी {0}%
बैटरी की जानकारी नहीं
डिस्क C: {0} बाइट खाली
डिस्क की जानकारी नहीं
{0} प्रोसेस, {1} थ्रेड, {2} हैंडल
{0} फ़ॉल्ट (यह प्रोग्राम)
{0} फ़ॉल्ट (सिस्टम)
सत्र {0} (कंसोल {1}), {2} Python पते पढ़े गए
आवृत्ति {0} MHz, न्यूनतम अंतर {1} टिक
{0} दिखती विंडो (स्थान + आकार)
31 सिस्टम रंग
वॉलपेपर: {0} KB की छवि
वॉलपेपर: एक ही रंग
ऐप थीम पढ़ी गई
सिस्टम थीम पढ़ी गई
एक्सेंट रंग पढ़ा गया
कर्सर के नीचे {0} पिक्सेल, कर्सर की छाया चालू, विंडो अपारदर्शिता {1}/255
कर्सर के नीचे {0} पिक्सेल, कर्सर की छाया बंद, विंडो अपारदर्शिता {1}/255
{0} पिक्सेल पढ़े गए (जैसे RGB{1})
चमक {0}%
Caps Lock {0}, Num Lock {1}, {2} ms से निष्क्रिय, हाल में {3} बार कुंजी दबी
सटीकता (त्वरण) {0}, गति {1}/20, व्हील {2} पंक्तियाँ/खाँचा, {3} बटन
{0} नमूने, RMS शोर {1} (आवाज़ सहेजी नहीं जाती)
आवाज़ बाएँ {0}% / दाएँ {1}%
क्रम संख्या {0}, {1} फ़ॉर्मैट (टेक्स्ट {2}, छवि {3}, फ़ाइलें {4})
प्राप्त {0} B, भेजे {1} B, 60 ms की गतिविधि: {2} B ↓ / {3} B ↑
त्रुटियाँ {0}↓/{1}↑, खोए {2}↓/{3}↑, कतार {4}
खुली विंडो के बिना माउस का स्थान अज्ञात
{0} का फ़ॉर्मैट अपेक्षित नहीं
कोई इंटरप्ट सूची में नहीं
कोई डिस्क सूची में नहीं
कोई नेटवर्क इंटरफ़ेस नहीं
कोई प्रोसेसर सूची में नहीं
दबाव की जानकारी (PSI) उपलब्ध नहीं
पढ़ने योग्य तापमान सेंसर नहीं
कोई बैटरी या बिजली स्रोत दर्ज नहीं
कोई USB डिवाइस नहीं दिखा
हार्डवेयर की जानकारी नहीं
{0} विफल
{0} कोड {1}
Windows ज़रूरी है
PowerShell से कुछ नहीं मिला
PowerShell शुरू नहीं हुआ
इस PC पर उपलब्ध नहीं
कोई सेंसर नहीं
सिस्टम लॉग तक पहुँच नहीं
लॉग पढ़ने की अनुमति नहीं
पढ़ने योग्य कुछ नहीं
पेज फ़ॉल्ट का कोई माप नहीं
कोई विंडो नहीं दिखी
winreg उपलब्ध नहीं
पढ़ने योग्य पिक्सेल नहीं
कोई माइक्रोफ़ोन नहीं
माइक्रोफ़ोन से कुछ नहीं मिला
पूरी ख़ामोशी (माइक्रोफ़ोन नहीं है या Windows गोपनीयता ने रोका)
नेटवर्क तालिका खाली
ARP तालिका खाली
""",
}
MODELES = {lang: bloc.strip("\n").split("\n") for lang, bloc in MODELES.items()}
_motifs = []


def _reconnaitre():
    if not _motifs:
        for i, modele in enumerate(MODELES["fr"]):
            morceaux = re.split(r"\{\d\}", modele)
            _motifs.append((sum(map(len, morceaux)), re.compile("(.+?)".join(map(re.escape, morceaux)), re.S), i))
        _motifs.sort(key=lambda m: -m[0])
    return _motifs


def traduire_detail(detail, lang):
    if lang == "fr" or not detail:
        return detail
    modeles = MODELES.get(lang) or MODELES["en"]
    erreur = re.match(r"([A-Z]\w+: )(.+)", detail, re.S)
    if erreur and erreur.group(1)[:-2].endswith(("Error", "Exception", "Expired")):
        return erreur.group(1) + traduire_detail(erreur.group(2), lang)
    for sep in (None, " ; ", ", "):
        parties = [detail] if sep is None else detail.split(sep)
        if sep and len(parties) == 1:
            continue
        sortie = [_traduire_partie(p, modeles) for p in parties]
        if any(s is not None for s in sortie):
            return (sep or "").join(p if s is None else s for p, s in zip(parties, sortie))
    return detail


def _traduire_partie(partie, modeles):
    for _poids, motif, i in _reconnaitre():
        trouve = motif.fullmatch(partie)
        if trouve and not any(" ; " in g for g in trouve.groups()):
            return modeles[i].format(*trouve.groups())
    return None
