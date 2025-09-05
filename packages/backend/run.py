#!/usr/bin/env python3
"""
Скрипт для запуска бэкенда
"""
import os
import sys
import subprocess

def setup_environment():
    """
    Подготавливает окружение для запуска
    """
    print("Настройка окружения...")
    
    # Создаем директории для tree-sitter
    os.makedirs("src/vendor", exist_ok=True)
    os.makedirs("src/build", exist_ok=True)
    
    # Устанавливаем зависимости, если они не установлены
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("Зависимости установлены успешно!")
    except subprocess.CalledProcessError as e:
        print(f"Ошибка при установке зависимостей: {e}")
        sys.exit(1)
        
    # Устанавливаем tree-sitter, если она не установлена
    try:
        import tree_sitter
        print("Tree-sitter уже установлен")
    except ImportError:
        print("Установка tree-sitter...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "tree-sitter"])
            print("Tree-sitter установлен успешно")
        except subprocess.CalledProcessError as e:
            print(f"Ошибка при установке tree-sitter: {e}")
            print("Продолжаем без tree-sitter (работа будет ограничена)")
    
    # Настраиваем грамматики Tree-sitter с помощью исправленного скрипта
    try:
        print("\nНастройка Tree-sitter грамматик...")
        subprocess.check_call([sys.executable, "fix_tree_sitter.py"])
    except subprocess.CalledProcessError as e:
        print(f"Предупреждение: Не удалось настроить Tree-sitter грамматики: {e}")
        print("Попытка использовать старый скрипт настройки...")
        try:
            subprocess.check_call([sys.executable, "src/setup_grammars.py"])
        except subprocess.CalledProcessError as e:
            print(f"Предупреждение: Не удалось настроить Tree-sitter грамматики: {e}")
            print("Продолжаем без настроенных грамматик (работа будет ограничена)")

def run_server():
    """
    Запускает бэкенд-сервер
    """
    print("Запуск сервера...")
    try:
        subprocess.check_call([sys.executable, "src/app.py"])
    except subprocess.CalledProcessError as e:
        print(f"Ошибка при запуске сервера: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nСервер остановлен.")

if __name__ == "__main__":
    setup_environment()
    run_server()