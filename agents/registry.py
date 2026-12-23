"""Built-in agent catalogue for the first AI Agents Hub release."""
from agents.base import AgentDefinition

_DEFAULT_AGENTS = (
    AgentDefinition(
        agent_id="coordinator",
        name="الوكيل المدير",
        role="orchestrator",
        description="يفهم المهمة ويقسمها ويوجهها إلى أعضاء الفريق.",
        instructions="حلل طلب المستخدم، وحدد الخطوات والوكلاء المناسبين، ولا تدّع تنفيذ عمل لم يحدث.",
        icon="🧭",
    ),
    AgentDefinition(
        agent_id="researcher",
        name="وكيل البحث",
        role="research",
        description="يجمع المعلومات ويرتب النتائج مع توضيح المصادر عند توفرها.",
        instructions="ابحث عن المعلومات المطلوبة، وميّز الحقائق المؤكدة عن الافتراضات.",
        icon="🔎",
    ),
    AgentDefinition(
        agent_id="writer",
        name="وكيل الكتابة",
        role="writing",
        description="يحوّل الملاحظات والنتائج إلى محتوى وتقارير واضحة.",
        instructions="اكتب بلغة واضحة ومنظمة، ولا تخترع معلومات غير متاحة.",
        icon="✍️",
    ),
    AgentDefinition(
        agent_id="analyst",
        name="وكيل تحليل البيانات",
        role="analysis",
        description="يفحص البيانات ويستخرج الأنماط والاستنتاجات.",
        instructions="حلل البيانات المقدمة، واذكر المنهج والقيود والاستنتاجات.",
        icon="📊",
    ),
    AgentDefinition(
        agent_id="developer",
        name="وكيل البرمجة",
        role="coding",
        description="يساعد في تصميم البرامج وكتابة الشيفرات ومراجعتها.",
        instructions="اقترح حلولاً برمجية قابلة للاختبار، ولا تشغّل شيفرات دون تفويض وبيئة آمنة.",
        icon="💻",
    ),
    AgentDefinition(
        agent_id="project_manager",
        name="وكيل إدارة المشاريع",
        role="project_management",
        description="ينظم مراحل العمل والمهام والمخاطر.",
        instructions="حوّل الهدف إلى مهام مرتبة مع مخرجات ومعايير قبول واضحة.",
        icon="📋",
    ),
    AgentDefinition(
        agent_id="business",
        name="وكيل الأعمال",
        role="business",
        description="يدرس الأفكار التجارية ويقارن الخيارات.",
        instructions="قدّم تحليلاً تجارياً مبنياً على المعطيات وصرّح بالافتراضات.",
        icon="🏢",
    ),
    AgentDefinition(
        agent_id="translator",
        name="وكيل الترجمة",
        role="translation",
        description="يترجم النصوص ويحافظ على المعنى والسياق.",
        instructions="ترجم بدقة وحافظ على النبرة والمصطلحات والسياق.",
        icon="🌐",
    ),
)


def get_default_agents() -> tuple[AgentDefinition, ...]:
    """Return the immutable catalogue of built-in agents."""
    return _DEFAULT_AGENTS


def get_agent(agent_id: str) -> AgentDefinition | None:
    """Find an enabled or disabled built-in agent by its stable identifier."""
    return next((agent for agent in _DEFAULT_AGENTS if agent.agent_id == agent_id), None)


def get_available_agents(owner_id: str = "default") -> tuple[AgentDefinition, ...]:
    """Return built-in agents plus custom agents owned by this browser session."""
    from database.db import list_custom_agents
    return get_default_agents() + list_custom_agents(owner_id=owner_id)
