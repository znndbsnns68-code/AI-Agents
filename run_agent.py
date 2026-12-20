from agent import run_agent

def main():
    print("مرحباً بك في نظام AI-Agents")
    print("اكتب سؤالك، أو اكتب exit للخروج.")

    while True:
        prompt = input("\nأنت: ")

        if prompt.lower() == "exit":
            print("تم إيقاف النظام.")
            break

        try:
            answer = run_agent(prompt)
            print("\nالمساعد:", answer)

        except Exception as e:
            print("حدث خطأ:", e)


if __name__ == "__main__":
    main()
