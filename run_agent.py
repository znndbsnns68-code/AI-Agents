"""Command-line interface for AI-Agents."""
from agent import run_agent, reset_memory

def main():
    print("مرحباً بك في نظام AI-Agents متعدد الوكلاء")
    print("الوكلاء: المحادثة، البحث، التحليل، والبرمجة.")
    print("اكتب exit للخروج أو reset لمسح ذاكرة المحادثة.\n")
    while True:
        try:
            prompt = input("أنت: ").strip()
            if prompt.lower() in {"exit", "quit"}:
                print("تم إيقاف النظام.")
                break
            if prompt.lower() == "reset":
                reset_memory()
                print("تم مسح ذاكرة المحادثة.")
                continue
            if not prompt:
                continue
            print("\nالمساعد:", run_agent(prompt), "\n")
        except (KeyboardInterrupt, EOFError):
            print("\nتم إيقاف النظام.")
            break
        except Exception as exc:
            print(f"حدث خطأ: {exc}")

if __name__ == "__main__":
    main()
