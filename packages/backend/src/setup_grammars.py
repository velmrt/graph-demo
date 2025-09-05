#!/usr/bin/env python3
"""
Скрипт для настройки и инициализации tree-sitter грамматик
"""
import os
import sys
import subprocess
from pathlib import Path

# Директории проекта
SCRIPT_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
VENDOR_DIR = SCRIPT_DIR / "vendor"
BUILD_DIR = SCRIPT_DIR / "build"

# Репозитории грамматик
GRAMMARS = {
    "python": "https://github.com/tree-sitter/tree-sitter-python",
    "javascript": "https://github.com/tree-sitter/tree-sitter-javascript",
    "typescript": "https://github.com/tree-sitter/tree-sitter-typescript"
}

def run_command(command, cwd=None):
    """
    Запускает команду и возвращает результат
    """
    try:
        result = subprocess.run(
            command, 
            cwd=cwd, 
            check=True, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True
        )
        return True, result.stdout
    except subprocess.CalledProcessError as e:
        return False, f"Ошибка: {e.stderr}"

def ensure_directories():
    """
    Создает необходимые директории
    """
    print("Создание директорий...")
    os.makedirs(VENDOR_DIR, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)
    return True

def clone_grammar_repos():
    """
    Клонирует репозитории с грамматиками
    """
    print("Клонирование репозиториев с грамматиками...")
    
    for grammar, repo_url in GRAMMARS.items():
        grammar_dir = VENDOR_DIR / f"tree-sitter-{grammar}"
        
        # Пропускаем, если директория уже существует
        if grammar_dir.exists():
            print(f"Грамматика {grammar} уже установлена в {grammar_dir}")
            continue
            
        print(f"Клонирование {grammar} из {repo_url}...")
        success, output = run_command(["git", "clone", repo_url, str(grammar_dir)])
        
        if not success:
            print(f"Не удалось клонировать грамматику {grammar}: {output}")
            return False
            
    return True

def build_typescript_parser():
    """
    Специальная обработка для TypeScript парсера,
    который находится в поддиректории
    """
    ts_dir = VENDOR_DIR / "tree-sitter-typescript" / "typescript"
    tsx_dir = VENDOR_DIR / "tree-sitter-typescript" / "tsx"
    
    if not ts_dir.exists():
        print("Директория TypeScript парсера не найдена")
        return False
        
    # Проверяем наличие tsx директории, но она не обязательна
    if not tsx_dir.exists():
        print("Директория TSX парсера не найдена, будет использован только TypeScript парсер")
    
    # Создаем символические ссылки на основном уровне vendor
    # для упрощения работы с библиотеками
    ts_link = VENDOR_DIR / "tree-sitter-typescript-ts"
    tsx_link = VENDOR_DIR / "tree-sitter-typescript-tsx"
    
    if os.path.exists(ts_link):
        os.remove(ts_link)
    if os.path.exists(tsx_link):
        os.remove(tsx_link)
    
    # В Unix используем симлинки, в Windows - копируем директории
    if os.name == 'posix':
        os.symlink(ts_dir, ts_link)
        os.symlink(tsx_dir, tsx_link)
    else:
        import shutil
        shutil.copytree(ts_dir, ts_link)
        shutil.copytree(tsx_dir, tsx_link)
        
    return True

def create_dummy_language_lib():
    """
    Создает пустую библиотеку языков для демо-версии,
    так как полноценная компиляция требует дополнительных настроек
    """
    print("Создание заглушки для библиотеки языков...")
    
    # Создаем пустой файл языков.so для демонстрации
    dummy_lib = BUILD_DIR / "languages.so"
    
    with open(dummy_lib, 'wb') as f:
        f.write(b'\0' * 10)  # Просто 10 нулевых байтов для демонстрации
        
    print(f"Заглушка создана: {dummy_lib}")
    print("ПРИМЕЧАНИЕ: В реальном приложении здесь должна быть компиляция tree-sitter")
    
    return True

def main():
    """
    Главная функция
    """
    print("Начало настройки Tree-sitter грамматик...")
    
    # Создание директорий
    if not ensure_directories():
        print("Не удалось создать необходимые директории")
        return False
        
    # Клонирование грамматик
    if not clone_grammar_repos():
        print("Не удалось клонировать репозитории с грамматиками")
        return False
    
    # Специальная обработка для TypeScript
    if "typescript" in GRAMMARS:
        if not build_typescript_parser():
            print("Не удалось настроить TypeScript парсер")
            return False
    
    # Создание заглушки для библиотеки языков
    if not create_dummy_language_lib():
        print("Не удалось создать заглушку для библиотеки языков")
        return False
    
    print("Настройка Tree-sitter грамматик завершена успешно!")
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)