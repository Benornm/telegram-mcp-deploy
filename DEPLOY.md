# פריסת telegram-mcp ב־Render — מדריך צעד־צעד

הקובץ הזה מלווה את ה־repo ‏`Benornm/telegram-mcp-deploy` (פרטי).
הקוד הוא chigwell/telegram-mcp בגרסה הנעוצה v3.3.50 — לא לשדרג ולא לערוך
את קוד השרת. הסטייה המכוונת היחידה היא באריזה (הסרת ffmpeg מה־Dockerfile)
ומסמכי הפריסה — הכול מתועד ב־`DEVIATIONS.md`. תוצאות האימות המקדים
ב־`RESULTS.md`.
**אין בקבצים האלה שום סוד.** כל הסודות מוזנים רק במסך ה־Environment של Render.

## שלב 0 — יצירת ה־repo (פעולה אחת שלך, כי אפליקציית ה־GitHub של Muse לא מורשית ליצור repos)

1. פתח [github.com/new](https://github.com/new).
2. שם: `telegram-mcp-deploy`, נראות: **Private**. לא לסמן README/gitignore/license — repo ריק לגמרי. **Create repository**.
3. אם תישאל על גישת אפליקציית Muse ל־repo — אשר/הוסף אותו לרשימת ה־repositories של ההתקנה.
4. חזור לצ'אט ואמור ל־Muse שה־repo קיים — הוא ידחוף את כל החבילה המוכנה (הקוד הנעוץ + render.yaml + המדריך הזה) ב־push אחד.

## שלב 1 — יצירת השירות ב־Render

1. היכנס ל־[dashboard.render.com](https://dashboard.render.com).
2. לחץ **New +** → **Blueprint**.
3. חבר את חשבון ה־GitHub (אם עדיין לא מחובר) ובחר את ה־repo ‏**telegram-mcp-deploy**.
4. Render יקרא את `render.yaml` ויציע שני שירותים: **telegram-mcp**
   (Docker, תוכנית Free, אזור Frankfurt) ו־**telegram-mtproto-probe**
   (בדיקת התקשורת, ראה שלב 1א). לחץ **Apply**.
5. במסך משתני הסביבה, מלא את הערכים שבשלב 2 — אלה שמסומנים `sync: false`.

## שלב 1א — בדיקת תקשורת MTProto מ־Render (ה־probe)

לפני שמשקיעים ב־session, מוודאים שהרשת של Render באמת מעבירה MTProto
(מה־VM של Muse זה נחסם — אומת חי). שירות ה־probe רץ עם credentials
מזויפים וללא שום חשבון/ session:

1. אחרי שהשירות **telegram-mtproto-probe** עולה, פתח בדפדפן:
   ‏`https://<כתובת-ה-probe>.onrender.com/`
2. חפש בשורת הסיכום: ‏`"mtproto_reachable": true` ו־`dcs_ok` ≥ 1 — התקשורת
   עובדת. ‏`false` עם 0/5 — גם Render חסום, ועוצרים לחשיבה מחדש.
3. פרטים מלאים על מה הבדיקה מוכיחה ומה לא: `probe/README.md`.
4. **אחרי שיש תשובה — מחק את שירות ה־probe מ־Render.** אין לו שום תפקיד
   נוסף, והוא צורך משעות ה־free המשותפות כשהוא ער.

## שלב 2 — הערכים שאתה ממלא בעצמך ב־Render

| משתנה | מה להזין |
|---|---|
| `TELEGRAM_API_ID` | המספר שקיבלת מ־my.telegram.org/apps (אותו אחד שכבר יצרת) |
| `TELEGRAM_API_HASH` | המחרוזת שקיבלת יחד איתו |
| `TELEGRAM_MCP_HTTP_TOKEN` | **המצא טוקן ארוך ואקראי** — לפחות 32 תווים, עדיף 48+, אותיות/ספרות/סימנים באנגלית בלבד (למשל ממחולל סיסמאות). **שמור אותו בצד** — אחר כך תדביק את אותו ערך בדיוק בכספת של Muse. הטוקן הזה הוא המפתח היחיד לדלת של השרת. |
| `TELEGRAM_SESSION_STRING` | **השאר ריק בשלב זה.** זה שלב נפרד ומאוחר יותר (ה־session ייווצר על ה־Mac שלך). |
| `MCP_ALLOWED_HOSTS` | אחרי שהשירות נוצר ויש לו כתובת: `<השם>.onrender.com:*` — למשל `telegram-mcp-xxxx.onrender.com:*` |
| `MCP_ALLOWED_ORIGINS` | אותו דבר עם https: ‏`https://<השם>.onrender.com:*` |

שאר המשתנים כבר מוגדרים ב־`render.yaml` (transport, read-only, שם המשתמש
benor_b וכו') — לא לגעת.

הערה על פורט: השרת קורא רק `MCP_PORT` (מוגדר 10000, ברירת המחדל של Render).
אם בלוגים של Render מופיע פורט אחר ($PORT שונה), שנה את `MCP_PORT` לאותו מספר
ובצע Manual Deploy.

## שלב 3 — למה לצפות אחרי הפריסה הראשונה

- ה־build (Docker) ייקח כמה דקות.
- **השירות לא יעלה סופית עדיין** — בלוגים תראה שגיאה כמו
  `Error: No Telegram session configured` או `Error starting client`.
  זה צפוי ומתוכנן: בדקנו מקומית והשרת מסרב לעלות בלי session תקף,
  ולכן אי־אפשר "לפרוס קודם ולהתחבר אחר כך" — ה־session הוא תנאי לעלייה.
- זה בסדר להשאיר את השירות במצב הזה עד שלב ה־session.

## אכיפה בצד השרת (מוגדר ב־render.yaml, בלי שינויי קוד)

- **משטח כלים מדויק:** ‏`TELEGRAM_EXPOSED_TOOLS` מוגדר בצורת ההחרגה של
  השרת עצמו: ‏`read-only` + רשימת `-` של 10 כלי־הקריאה עם תופעות הלוואי.
  אומת בתהליך מול הקוד הנעוץ: נחשפים **בדיוק 60 הכלים** מרשימת ההיתר
  שסוכמה (ולא ~70 כמו ב־read-only רגיל). שגיאת הקלדה בשם כלי תפיל את
  העלייה בקול — בכוונה.
- **הגבלת צ'אטים:** ‏`TELEGRAM_ALLOWED_CHAT_IDS=0` — ערך sentinel. שים לב:
  ערך ריק/חסר בשרת הזה אומר "אין הגבלה בכלל" (אומת בקוד ובטסטים), ולכן
  לא משתמשים בו. ‏`0` הוא מזהה שלא יכול להתקיים, אז רשימת ההיתר פעילה
  ולא תואמת כלום: כל קריאה לצ'אט ספציפי תידחה בשרת עצמו. כלים בלי
  פרמטר צ'אט (כמו `get_me`) לא נחסמים במנגנון הזה.
- **גילוי צ'אטים (פעם אחת, יחד עם Muse):** תחת ה־sentinel,
  ‏`list_chats`/`get_chats` מחזירים רשימה מסוננת (ריקה). כדי שתבחר אילו
  צ'אטים לאשר: מסירים זמנית ומבוקרת את המשתנה ב־Render, מריצים
  ‏`list_chats` דרך הלקוח האוכף של Muse (שממשיך לחסום קריאות לצ'אטים
  ספציפיים), אתה מאשר שמות/מזהים, ואז מגדירים את
  ‏`TELEGRAM_ALLOWED_CHAT_IDS` לרשימה האמיתית ומפרסים מחדש. לא משאירים
  את השירות בלי המשתנה מעבר לחלון הגילוי.

## שלב 4 — בהמשך (לא עכשיו, ייעשה יחד עם Muse)

1. ייצור session ב־QR על ה־Mac שלך (עם session_string_generator.py).
2. הדבקת ה־session string לתוך `TELEGRAM_SESSION_STRING` ב־Render + Manual Deploy.
3. חיבור ה־Custom Connector של Muse עם אותו Bearer token מהכספת.
4. גילוי ואישור צ'אטים לפי הנוהל למעלה, ורק אז הגדרת
   ‏`TELEGRAM_ALLOWED_CHAT_IDS` לרשימה האמיתית ב־Render.

## מגבלות וכללים קבועים

- **מופע אחד בלבד** (numInstances: 1) — אותו session משני מקומות בו־זמנית
  יגרום לטלגרם לשרוף אותו.
- תוכנית Free: השירות נרדם אחרי 15 דקות בלי תנועה, והקריאה הראשונה אחר כך
  לוקחת כדקה. 750 שעות חינם חודשיות משותפות לכל ה־workspace (כולל שירות ה־Oura).
- Read-only תמיד: `TELEGRAM_EXPOSED_TOOLS` בצורת ההחרגה המדויקת שב־render.yaml
  (בדיוק 60 כלים), ‏`TELEGRAM_ALLOWED_CHAT_IDS` אף פעם לא ריק (sentinel `0`
  עד לאישור צ'אטים), תמלול כבוי, אין GROQ_API_KEY, אין
  TELEGRAM_MEDIA_BASE_URL — לא לשנות בלי סקירת קוד חוזרת.
- בלי ffmpeg: הוסר מה־Dockerfile בכוונה (ראה `DEVIATIONS.md`).
- שדרוג גרסת telegram-mcp = סקירת אבטחה חוזרת. ה־pin נשאר v3.3.50.
