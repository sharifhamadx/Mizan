خطوات الرفع على Render
1) ارفع هذا المجلد على GitHub (مستودع Private).
2) في Render: New > Blueprint، واختر المستودع.
3) عند الطلب، أدخل ADMIN_EMAIL وADMIN_PASSWORD (لا تكتبهما في أي ملف).
4) انتظر البناء ثم افتح الرابط وسجّل دخولك بحساب المدير.
تشغيل محلي: pip install -r requirements.txt ثم ADMIN_EMAIL=you@x.com ADMIN_PASSWORD=... flask --app app run
