import os

from dotenv import load_dotenv

from app.agent import handle

load_dotenv()


def main():
    print(f"{os.getenv('APP_NAME', 'Smart Task Assistant')} (type 'quit' to exit)")
    while True:
        command = input("> ")
        if command.strip() == "quit":
            break
        print(handle(command))


if __name__ == "__main__":
    main()
