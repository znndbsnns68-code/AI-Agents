class AIAgent:
    def __init__(self, name):
        self.name = name

    def think(self, task):
        print(f"الوكيل {self.name} يستقبل المهمة:")
        print(task)

    def run(self, task):
        print("جاري تنفيذ المهمة...")
        self.think(task)
        print("انتهت المهمة بنجاح!")


if __name__ == "__main__":
    agent = AIAgent("المساعد الذكي")
    agent.run("تشغيل أول وكيل ذكاء اصطناعي")
