# AI-Agents

منظومة وكلاء ذكاء اصطناعي متعددة التخصصات باستخدام Google Gemini، مع واجهة ويب عربية موحدة.

## الوكلاء
- **Coordinator**: يصنّف الطلب ويوجهه تلقائياً إلى الوكيل المناسب.
- **Search Agent**: يبحث عبر Google Search grounding ويعرض المصادر التي أعادتها الخدمة.
- **Coding Agent**: يساعد في كتابة البرامج وتصحيحها وشرحها وتشغيلها اختيارياً داخل Daytona Sandbox.
- **Analysis Agent**: ينفذ التحليل والمقارنة والاستدلال المنظم.
- **Chat Agent**: يتعامل مع المحادثة العامة ويستخدم سجل محادثة مؤقتاً.

## تشغيل الواجهة الرسومية
1. ثبّت Python 3.10 أو أحدث.
2. انسخ `.env.example` إلى ملف باسم `.env` وأضف مفتاحي Gemini وDaytona.
3. ثبّت الاعتماديات:
   `python -m pip install -r requirements.txt`
4. شغّل الواجهة:
   `streamlit run app.py`
5. افتح العنوان المحلي الذي يظهر في الطرفية (عادةً `http://localhost:8501`).

## استخدام الواجهة
- اختر **تلقائي** ليحدد المنسّق الوكيل الأنسب.
- أو اختر المحادثة أو البحث أو البرمجة أو التحليل لتوجيه الطلب مباشرة.
- استخدم زر **مسح المحادثة** لمسح سجل الواجهة الحالي.

## الإعدادات والأمان
- `GEMINI_API_KEY`: مفتاح Gemini API.
- `DAYTONA_API_KEY`: مفتاح Daytona API؛ يقرأه التطبيق من متغير البيئة أو Streamlit Secrets. لا تضعه في الشيفرة ولا ترفعه إلى GitHub.
- `GEMINI_MODEL`: اسم نموذج Gemini.
- تشغيل الأكواد لا يتم على خادم Streamlit. عند غياب مفتاح Daytona يبقى التنفيذ معطلاً (fail-closed)، ولا يوجد fallback محلي.
- ينشئ التطبيق Sandbox مؤقتاً لكل طلب مع حظر كل اتصالات الشبكة الصادرة، ويرسل الشيفرة عبر وسيط argv مشفر Base64 لتجنب تفسيرها بواسطة shell، ثم يطلب حذف البيئة وينتظر تأكيد الحذف.
- اختبارات الوحدة تستخدم محاكاة SDK فقط ولا تثبت الاتصال الفعلي بخدمة Daytona. الاختبار الحي يحتاج إلى `DAYTONA_API_KEY` صالحاً في بيئة النشر.


## Supabase hosted persistence and authentication

For Streamlit Cloud, configure these values in the app's **Settings → Secrets**:
```toml
SUPABASE_URL = "https://YOUR_PROJECT_REF.supabase.co"
SUPABASE_ANON_KEY = "YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY"
```
Use the project's publishable key (or legacy anon key). **Never put the Secret/service_role key in Streamlit Secrets or client-facing application code.**

Before launching the updated app, open the Supabase project's SQL Editor and run the complete script in `supabase/schema.sql`. It creates the persistent agent/task tables and enables row-level security so signed-in users can access only their own rows.

The app uses Supabase email/password authentication. If email confirmation is enabled, confirm the signup email before signing in. Existing SQLite records are not automatically migrated; the previous hosted SQLite database may already have been ephemeral.
