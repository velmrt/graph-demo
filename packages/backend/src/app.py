from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
import sys
import traceback
import socket
import tempfile
import shutil
import git
import requests
from urllib.parse import urlparse
from parser import CodeParser
from graph import GraphBuilder

app = Flask(__name__)
# Настраиваем CORS, явно разрешая запросы с фронтенда
CORS(app, resources={r"/api/*": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4200", "http://127.0.0.1:4200"]}})

@app.route('/api/parse', methods=['POST'])
def parse_directory():
    """
    Маршрут для парсинга директории и получения дерева файлов
    """
    try:
        data = request.json
        directory = data.get('directory')
        
        if not directory:
            return jsonify({
                'success': False,
                'error': 'Не указан путь к директории'
            }), 400
            
        if not os.path.exists(directory):
            return jsonify({
                'success': False,
                'error': f'Директория не существует: {directory}'
            }), 400
            
        if not os.path.isdir(directory):
            return jsonify({
                'success': False,
                'error': f'Указанный путь не является директорией: {directory}'
            }), 400
        
        # Создаем парсер и получаем дерево файлов
        parser = CodeParser()
        file_tree = parser.get_file_tree(directory)
        
        if not file_tree:
            return jsonify({
                'success': False,
                'error': f'Не удалось построить дерево файлов для директории: {directory}'
            }), 400
        
        return jsonify({
            'success': True,
            'data': {
                'fileTree': file_tree
            }
        })
    except Exception as e:
        print(f"Ошибка в маршруте /api/parse: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Ошибка при обработке запроса: {str(e)}'
        }), 500

@app.route('/api/graph', methods=['POST'])
def get_graph():
    """
    Маршрут для получения данных графа кода для указанной директории
    """
    data = request.json
    directory = data.get('directory')
    # Параметры для определения типа графа
    graph_type = data.get('graph_type', 'file')  # По умолчанию файловый граф
    tree_view = data.get('tree_view', False)  # По умолчанию обычный граф, не древовидный
    
    if not directory or not os.path.exists(directory):
        return jsonify({
            'success': False,
            'error': 'Указан некорректный путь к директории'
        }), 400
    
    try:
        # Создаем парсер и анализируем директорию
        parser = CodeParser()
        file_tree = parser.get_file_tree(directory)
        
        if not file_tree:
            return jsonify({
                'success': False,
                'error': f'Не удалось построить дерево файлов для директории: {directory}'
            }), 400
            
        # Парсим директорию
        try:
            parsed_files = parser.parse_directory(directory)
        except Exception as e:
            print(f"Ошибка при парсинге директории: {e}")
            traceback.print_exc()
            parsed_files = []  # Используем пустой список в случае ошибки
        
        # Создаем построитель графа и генерируем граф
        try:
            graph_builder = GraphBuilder()
            # Определяем тип графа на основе параметров
            import_based = graph_type.lower() == 'import'
            graph = graph_builder.build_graph(file_tree, parsed_files, import_based, tree_view)
        except Exception as e:
            print(f"Ошибка при построении графа: {e}")
            traceback.print_exc()
            # Создаем пустой граф в случае ошибки
            graph = {
                'nodes': [
                    {
                        'id': 'root',
                        'label': 'Корневая директория',
                        'type': 'directory',
                        'style': {'fill': '#91D5FF'}
                    }
                ],
                'edges': []
            }
        
        return jsonify({
            'success': True,
            'data': {
                'fileTree': file_tree,
                'parsedFiles': parsed_files,
                'graph': graph,
                'graphType': 'tree' if tree_view else ('import' if import_based else 'file')
            }
        })
    except Exception as e:
        print(f"Общая ошибка в маршруте /api/graph: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Ошибка при обработке запроса: {str(e)}'
        }), 500
        
@app.route('/api/github-graph', methods=['POST'])
def get_github_graph():
    """
    Маршрут для получения данных графа кода из GitHub репозитория
    """
    data = request.json
    repo_url = data.get('repoUrl')
    
    if not repo_url:
        return jsonify({
            'success': False,
            'error': 'Не указан URL GitHub репозитория'
        }), 400
    
    # Проверяем формат URL
    try:
        parsed_url = urlparse(repo_url)
        if parsed_url.netloc != 'github.com':
            return jsonify({
                'success': False,
                'error': 'Указанный URL не является ссылкой на GitHub репозиторий'
            }), 400
            
        # Извлекаем owner/repo из URL
        path_parts = parsed_url.path.strip('/').split('/')
        if len(path_parts) < 2:
            return jsonify({
                'success': False,
                'error': 'Неверный формат URL GitHub репозитория'
            }), 400
            
        owner = path_parts[0]
        repo_name = path_parts[1]
        
        # Проверяем доступность репозитория
        api_url = f"https://api.github.com/repos/{owner}/{repo_name}"
        response = requests.get(api_url)
        if response.status_code != 200:
            return jsonify({
                'success': False,
                'error': f'Репозиторий не найден или недоступен: {owner}/{repo_name}'
            }), 400
            
    except Exception as e:
        print(f"Ошибка при проверке URL репозитория: {e}")
        return jsonify({
            'success': False,
            'error': f'Ошибка при обработке URL: {str(e)}'
        }), 400
    
    # Создаем временную директорию для клонирования репозитория
    temp_dir = None
    try:
        temp_dir = tempfile.mkdtemp(prefix="github_repo_")
        print(f"Создана временная директория для клонирования: {temp_dir}")
        
        # Клонируем репозиторий
        try:
            print(f"Клонирование репозитория {repo_url} в {temp_dir}...")
            git.Repo.clone_from(repo_url, temp_dir)
            print("Клонирование успешно завершено")
        except Exception as e:
            print(f"Ошибка при клонировании репозитория: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': f'Ошибка при клонировании репозитория: {str(e)}'
            }), 500
        
        # Анализируем код так же, как и локальную директорию
        try:
            # Создаем парсер и анализируем директорию
            parser = CodeParser()
            file_tree = parser.get_file_tree(temp_dir)
            
            if not file_tree:
                return jsonify({
                    'success': False,
                    'error': f'Не удалось построить дерево файлов для репозитория'
                }), 400
                
            # Парсим директорию
            try:
                parsed_files = parser.parse_directory(temp_dir)
            except Exception as e:
                print(f"Ошибка при парсинге директории: {e}")
                traceback.print_exc()
                parsed_files = []  # Используем пустой список в случае ошибки
            
            # Создаем построитель графа и генерируем граф
            try:
                graph_builder = GraphBuilder()
                # Для GitHub репозиториев используем тоже выбранные параметры графа
                graph_type = data.get('graph_type', 'file')
                tree_view = data.get('tree_view', False)
                import_based = graph_type.lower() == 'import'
                graph = graph_builder.build_graph(file_tree, parsed_files, import_based, tree_view)
            except Exception as e:
                print(f"Ошибка при построении графа: {e}")
                traceback.print_exc()
                # Создаем пустой граф в случае ошибки
                graph = {
                    'nodes': [
                        {
                            'id': 'root',
                            'label': f'Репозиторий GitHub: {owner}/{repo_name}',
                            'type': 'directory',
                            'style': {'fill': '#91D5FF'}
                        }
                    ],
                    'edges': []
                }
            
            return jsonify({
                'success': True,
                'data': {
                    'fileTree': file_tree,
                    'parsedFiles': parsed_files,
                    'graph': graph,
                    'graphType': 'tree' if tree_view else ('import' if import_based else 'file'),
                    'repoInfo': {
                        'owner': owner,
                        'name': repo_name,
                        'url': repo_url
                    }
                }
            })
            
        except Exception as e:
            print(f"Ошибка при анализе репозитория: {e}")
            traceback.print_exc()
            return jsonify({
                'success': False,
                'error': f'Ошибка при анализе репозитория: {str(e)}'
            }), 500
            
    finally:
        # Удаляем временную директорию
        if temp_dir:
            try:
                shutil.rmtree(temp_dir)
                print(f"Временная директория удалена: {temp_dir}")
            except Exception as e:
                print(f"Ошибка при удалении временной директории: {e}")

@app.route('/api/file', methods=['POST'])
def get_file_info():
    """
    Маршрут для получения детальной информации о конкретном файле
    """
    try:
        data = request.json
        file_path = data.get('filePath')
        
        if not file_path:
            return jsonify({
                'success': False,
                'error': 'Не указан путь к файлу'
            }), 400
            
        if not os.path.exists(file_path):
            return jsonify({
                'success': False,
                'error': f'Файл не существует: {file_path}'
            }), 400
            
        if not os.path.isfile(file_path):
            return jsonify({
                'success': False,
                'error': f'Указанный путь не является файлом: {file_path}'
            }), 400
        
        # Парсим информацию о файле
        parser = CodeParser()
        file_info = parser.parse_file(file_path)
        
        if not file_info:
            return jsonify({
                'success': False,
                'error': 'Не удалось проанализировать файл'
            }), 400
        
        return jsonify({
            'success': True,
            'data': file_info
        })
    except Exception as e:
        print(f"Ошибка в маршруте /api/file: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Ошибка при обработке запроса: {str(e)}'
        }), 500

# Добавляем маршрут для проверки доступности API
@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Маршрут для проверки доступности API
    """
    return jsonify({
        'success': True,
        'message': 'API работает',
        'version': '1.0.0'
    })

def is_port_in_use(port):
    """Проверка доступности порта"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def find_free_port(start_port, max_attempts=10):
    """Поиск свободного порта, начиная с указанного"""
    for port_attempt in range(start_port, start_port + max_attempts):
        if not is_port_in_use(port_attempt):
            return port_attempt
    return None

if __name__ == '__main__':
    # Поиск свободного порта, начиная с порта 3001
    default_port = 3001
    port = find_free_port(default_port)
    
    if port is None:
        print(f"Не удалось найти свободный порт в диапазоне {default_port}-{default_port + 10 - 1}")
        sys.exit(1)
    
    print(f"Запуск Flask API на http://localhost:{port}")
    print("CORS настроен для источников: http://localhost:5173, http://127.0.0.1:5173, http://localhost:4200, http://127.0.0.1:4200")
    
    try:
        app.run(host='0.0.0.0', port=port, debug=True)
    except OSError as e:
        print(f"Ошибка при запуске сервера: {e}")
        sys.exit(1)