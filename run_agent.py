from agent import AIAgent

def start():
    agent = AIAgent("AI Assistant")

    print("مرحباً بك في نظام الوكلاء الذكي!")

    while True:
        task = input("اكتب مهمتك (أو exit للخروج): ")

        if task.lower() == "exit":
            break

        agent.run(task)

if __name__ == "__main__":
    start()
