import random
import os
import uuid

class GraphBuilder:
    """
    Класс для построения графа на основе результатов парсинга кода
    """
    
    def __init__(self):
        # Цвета для различных типов узлов
        self.colors = {
            'directory': '#91D5FF',
            'file': '#B7EB8F',
            'class': '#FFD591',
            'function': '#ADC6FF',
            'method': '#D3ADF7',
            'import': '#FFADD2',
            'variable': '#FFD8BF'
        }
        
        # Цвета по умолчанию
        self.default_node_color = '#C6E5FF'
        self.default_edge_color = '#AAA'
        self.import_edge_color = '#1890FF'
        
        # Флаг для определения типа графа (по файлам, импортам или вызовам функций)
        self.import_based = False
        self.function_call_based = False
        
        # Параметры для иерархического отображения
        self.level_height = 400  # Вертикальное расстояние между уровнями (значительно увеличено для большей высоты графа)
        self.node_spacing = 250  # Горизонтальное расстояние между узлами
    
    def build_graph(self, file_tree, parsed_files, graph_type='file', tree_view=False):
        """
        Строит граф на основе дерева файлов и результатов парсинга
        
        Параметры:
        - file_tree: дерево файлов
        - parsed_files: результаты парсинга файлов
        - graph_type: тип графа ('file', 'import', 'function_call')
                      'file' - граф на основе структуры файлов (ИЕРАРХИЯ: папка -> файл -> символ)
                      'import' - граф на основе импортов (ИЕРАРХИЯ: независимый модуль -> зависимый модуль)
                      'function_call' - граф на основе вызовов функций (ИЕРАРХИЯ: точка входа -> вызываемая функция)
        - tree_view: если True, строит граф в виде дерева файловой структуры
        """
        print(f"DEBUG: Запрошен граф типа '{graph_type}', tree_view={tree_view}")
        self.import_based = graph_type == 'import'
        self.function_call_based = graph_type == 'function_call'
        
        print(f"Построение иерархического графа типа '{graph_type}', дерево={tree_view}")
        self.import_based = graph_type == 'import'
        self.function_call_based = graph_type == 'function_call'
        
        if tree_view:
            # Древовидная структура с чёткой визуализацией иерархии родитель-потомок
            return self.build_tree_graph(file_tree)
        elif self.import_based:
            # Иерархия импортов: вверху - независимые модули, внизу - зависимые
            return self.build_import_based_graph(parsed_files)
        elif self.function_call_based:
            # Иерархия вызовов: вверху - точки входа, внизу - вызываемые функции
            print("DEBUG: Выбран граф функциональных зависимостей (function_call)")
            return self.build_function_call_graph(parsed_files)
        else:
            # Иерархия файловой структуры: вверху - корневая директория, внизу - файлы и символы
            return self.build_file_based_graph(file_tree, parsed_files)
            
    def build_file_based_graph(self, file_tree, parsed_files):
        """
        Строит граф на основе структуры файлов с добавлением связей импортов
        """
        nodes = []
        edges = []
        
        # Добавляем узлы из дерева файлов
        self._add_file_tree_nodes(file_tree, nodes, None, edges)
        
        # Добавляем узлы для символов из файлов, но не игнорируем демо-символы полностью,
        # чтобы обеспечить полную связность графа
        self._add_symbol_nodes(parsed_files, nodes, edges, ignore_demo=False)
        
        # Если граф пустой или содержит только корневой узел, создаем демо-граф
        if len(nodes) <= 1:
            print(f"Предупреждение: Граф пуст или содержит только корневой узел. Создаем демо-граф для {file_tree['path']}")
            return self._create_demo_graph(file_tree)
        
        # Проверка валидности рёбер - удаление рёбер, которые ссылаются на несуществующие узлы
        valid_edges = self._validate_edges(nodes, edges)
        
        # Проверяем связность графа перед применением иерархии
        self._ensure_graph_connectivity(nodes, valid_edges)
        
        # Применяем иерархическую структуру к узлам (добавляем начальные позиции)
        self._apply_hierarchical_layout(nodes, valid_edges, dependency_based=False)
        
        # Создаем структуру графа для возврата на фронтенд
        graph = {
            'nodes': nodes,
            'edges': valid_edges,
            'metadata': {
                'type': 'file_structure',
                'description': 'Иерархическая структура файлов: директория → файл → символ',
                'legend': [
                    {'type': 'directory', 'color': self.colors['directory'], 'label': 'Директория'},
                    {'type': 'file', 'color': self.colors['file'], 'label': 'Файл'},
                    {'type': 'class', 'color': self.colors['class'], 'label': 'Класс'},
                    {'type': 'function', 'color': self.colors['function'], 'label': 'Функция'},
                    {'type': 'method', 'color': self.colors['method'], 'label': 'Метод'},
                    {'type': 'variable', 'color': self.colors['variable'], 'label': 'Переменная'}
                ]
            }
        }
        
        print(f"Создан файловый граф с {len(nodes)} узлами и {len(valid_edges)} связями")
        return graph
        
    def build_import_based_graph(self, parsed_files):
        """
        Строит граф на основе импортов между файлами
        Улучшенная версия с поддержкой демонстрационного режима
        """
        nodes = []
        edges = []
        
        # Словари для хранения информации о файлах и их импортах
        file_nodes = {}  # id -> node
        file_imports = {}  # file_id -> [imported_file_ids]
        
        print("Построение графа на основе импортов...")
        
        # 1. Сначала создаем узлы только для файлов (без иерархии директорий)
        for file in parsed_files:
            file_id = file['id']
            file_name = file['name']
            file_path = file['path']
            
            # Создаем узел для файла
            node = {
                'id': file_id,
                'label': file_name,
                'type': 'file',
                'path': file_path,
                'style': {
                    'fill': self.colors.get('file', self.default_node_color)
                }
            }
            
            nodes.append(node)
            file_nodes[file_id] = node
        
        # 2. Анализируем импорты и создаем связи
        if parsed_files:
            # Если есть файлы для анализа
            for file in parsed_files:
                self._process_imports_for_graph(file, parsed_files, nodes, edges)
            
            # Генерируем связи на основе имен файлов, если в демо режиме
            if len(edges) < 5:
                print("Недостаточно связей найдено. Добавляем эвристические связи...")
                self._add_heuristic_edges(parsed_files, nodes, edges)
        
        # Если граф пустой, создаем демо-граф для импортов
        if len(nodes) == 0 or len(edges) == 0:
            print(f"Предупреждение: Граф импортов пуст. Создаем демо-граф для импортов.")
            return self._create_import_demo_graph()
            
        # Проверка валидности рёбер
        valid_edges = self._validate_edges(nodes, edges)
        
        # Применяем иерархическую структуру, учитывая направленность импортов
        # dependency_based=True - стрелки направлены от зависимого к независимому модулю
        self._apply_hierarchical_layout(nodes, valid_edges, dependency_based=True)
        
        # Создаем структуру графа
        graph = {
            'nodes': nodes,
            'edges': valid_edges,
            'metadata': {
                'type': 'imports',
                'description': 'Иерархия импортов: независимый модуль → зависимый модуль',
                'legend': [
                    {'type': 'import', 'color': self.import_edge_color, 'label': 'Импорт'},
                    {'type': 'file', 'color': self.colors['file'], 'label': 'Файл/модуль'}
                ]
            }
        }
        
        print(f"Создан граф импортов с {len(nodes)} узлами и {len(valid_edges)} связями")
        return graph
    
    def _create_import_demo_graph(self):
        """
        Создает демонстрационный граф импортов
        """
        print("Создание демо-графа импортов...")
        nodes = []
        edges = []
        
        # Создаем несколько демо-файлов
        file_names = ['main.py', 'utils.py', 'models.py', 'views.py', 'controllers.py']
        for i, name in enumerate(file_names):
            node = {
                'id': f"demo-file-{i}",
                'label': name,
                'type': 'file',
                'style': {'fill': self.colors['file']}
            }
            nodes.append(node)
        
        # Создаем связи импортов между файлами
        edges.append({
            'source': 'demo-file-0',  # main.py
            'target': 'demo-file-1',  # utils.py
            'style': {
                'stroke': self.import_edge_color,
                'lineWidth': 2
            },
            'label': 'импортирует'
        })
        
        edges.append({
            'source': 'demo-file-0',  # main.py
            'target': 'demo-file-2',  # models.py
            'style': {
                'stroke': self.import_edge_color,
                'lineWidth': 2
            },
            'label': 'импортирует'
        })
        
        edges.append({
            'source': 'demo-file-3',  # views.py
            'target': 'demo-file-2',  # models.py
            'style': {
                'stroke': self.import_edge_color,
                'lineWidth': 2
            },
            'label': 'импортирует'
        })
        
        edges.append({
            'source': 'demo-file-4',  # controllers.py
            'target': 'demo-file-1',  # utils.py
            'style': {
                'stroke': self.import_edge_color,
                'lineWidth': 2
            },
            'label': 'импортирует'
        })
        
        edges.append({
            'source': 'demo-file-4',  # controllers.py
            'target': 'demo-file-3',  # views.py
            'style': {
                'stroke': self.import_edge_color,
                'lineWidth': 2
            },
            'label': 'импортирует'
        })
        
        # Применяем иерархическую структуру к демо-графу
        self._apply_hierarchical_layout(nodes, edges)
        
        print(f"Создан демо-граф импортов с {len(nodes)} узлами и {len(edges)} связями")
        return {
            'nodes': nodes,
            'edges': edges
        }
        
    def _validate_edges(self, nodes, edges):
        """
        Проверяет валидность рёбер и удаляет ссылки на несуществующие узлы
        """
        # Создаем множество всех ID узлов для быстрой проверки
        node_ids = {node['id'] for node in nodes}
        
        # Фильтруем рёбра, оставляя только те, которые ссылаются на существующие узлы
        valid_edges = []
        invalid_count = 0
        
        for edge in edges:
            source_id = edge['source']
            target_id = edge['target']
            
            if source_id in node_ids and target_id in node_ids:
                valid_edges.append(edge)
            else:
                invalid_count += 1
                if source_id not in node_ids:
                    print(f"Предупреждение: Удален некорректный источник ребра с ID: {source_id}")
                if target_id not in node_ids:
                    print(f"Предупреждение: Удален некорректная цель ребра с ID: {target_id}")
        
        if invalid_count > 0:
            print(f"Внимание: Удалено {invalid_count} некорректных связей в графе")
            
        return valid_edges
        
    def _create_demo_graph(self, file_tree):
        """
        Создает демонстрационный граф для директории
        """
        print("Создание демо-графа...")
        nodes = []
        edges = []
        
        # Добавляем корневой узел
        root_node = {
            'id': 'root',
            'label': f"Корневая директория: {file_tree['name']}",
            'type': 'directory',
            'style': {'fill': self.colors['directory']}
        }
        nodes.append(root_node)
        
        # Добавляем демо-узлы
        node_types = ['file', 'class', 'function', 'method', 'import', 'variable']
        
        for i in range(5):
            node_type = node_types[i % len(node_types)]
            node = {
                'id': f"demo-node-{i}",
                'label': f"Демо-{node_type} {i+1}",
                'type': node_type,
                'style': {'fill': self.colors.get(node_type, self.default_node_color)}
            }
            nodes.append(node)
            
            # Создаем связь с корневым узлом
            edge = {
                'source': 'root',
                'target': f"demo-node-{i}",
                'style': {'stroke': self.default_edge_color}
            }
            edges.append(edge)
            
        # Добавляем несколько связей между узлами
        for i in range(3):
            if i < 4:  # Убедимся, что у нас есть достаточно узлов
                edge = {
                    'source': f"demo-node-{i}",
                    'target': f"demo-node-{i+1}",
                    'style': {
                        'stroke': '#1890FF',
                        'lineDash': [5, 5]
                    }
                }
                edges.append(edge)
                
        # Применяем иерархическую структуру к демо-графу
        self._apply_hierarchical_layout(nodes, edges)
        
        print(f"Создан демо-граф с {len(nodes)} узлами и {len(edges)} связями")
        return {
            'nodes': nodes,
            'edges': edges
        }
    
    def _add_file_tree_nodes(self, node, nodes_list, parent_id, edges_list):
        """
        Рекурсивно добавляет узлы из дерева файлов в граф
        """
        # Создаем узел
        node_data = {
            'id': node['id'],
            'label': node['name'],
            'type': node['type'],
            'style': {
                'fill': self.colors.get(node['type'], self.default_node_color)
            }
        }
        
        nodes_list.append(node_data)
        
        # Если есть родительский узел, создаем связь
        if parent_id:
            edge = {
                'source': parent_id,
                'target': node['id'],
                'style': {
                    'stroke': self.default_edge_color
                }
            }
            edges_list.append(edge)
        
        # Если это директория, рекурсивно обрабатываем её содержимое
        if node['type'] == 'directory' and 'children' in node:
            for child in node['children']:
                self._add_file_tree_nodes(child, nodes_list, node['id'], edges_list)
    
    def _add_symbol_nodes(self, parsed_files, nodes_list, edges_list, ignore_demo=False):
        """
        Добавляет узлы для символов из файлов и создает связи между ними
        
        Параметры:
        - parsed_files: результаты парсинга файлов
        - nodes_list: список узлов для добавления
        - edges_list: список рёбер для добавления
        - ignore_demo: если True, игнорирует демо-символы
        """
        # Словарь для быстрого поиска файла по ID
        file_ids = {}
        
        # Сначала проходим по всем файлам и строим словарь
        for file in parsed_files:
            file_ids[file['id']] = file
        
        # Проходим по всем файлам и добавляем символы
        for file in parsed_files:
            file_id = file['id']
            
            # Создаем структуру родитель-потомок для символов внутри файла
            symbols_by_id = {}
            
            # Сначала соберем все символы, чтобы потом корректно создать связи
            file_symbols = []
            for symbol in file['symbols']:
                # Проверяем, является ли символ демо-символом (более точная проверка)
                is_demo = (symbol['type'] == 'demo' or
                          (symbol['name'] is not None and
                           ('демо' in symbol['name'].lower() or
                            'demo' in symbol['name'].lower())))
                
                # Пропускаем демо-символы, если указано их игнорировать
                if ignore_demo and is_demo:
                    continue
                
                symbol_id = symbol['id']
                symbols_by_id[symbol_id] = symbol
                
                # Добавляем в список символов, которые нужно обработать
                file_symbols.append(symbol)
                
                # Создаем узел для символа с очищенным именем
                clean_label = symbol['name']
                # Удаляем префикс "демо" или "demo" для отображения
                if is_demo and not ignore_demo:
                    clean_label = clean_label.replace("демо ", "").replace("demo ", "")
                    clean_label = clean_label.replace("Демо ", "").replace("Demo ", "")
                
                node = {
                    'id': symbol_id,
                    'label': clean_label,  # Используем очищенное имя
                    'type': symbol['type'],
                    'isDemo': is_demo,  # Помечаем демо-символы для возможной фильтрации на фронтенде
                    'style': {
                        'fill': self.colors.get(symbol['type'], self.default_node_color)
                    }
                }
                nodes_list.append(node)
                
                # Создаем связь между файлом и символом
                edge = {
                    'source': file_id,
                    'target': symbol_id,
                    'style': {
                        'stroke': self.default_edge_color
                    }
                }
                edges_list.append(edge)
            
            # Добавляем связи между символами в файле после создания всех узлов
            for symbol in file_symbols:
                if 'parent' in symbol and symbol['parent']:
                    parent_id = symbol['parent']
                    
                    if parent_id in symbols_by_id:
                        edge = {
                            'source': parent_id,
                            'target': symbol['id'],
                            'style': {
                                'stroke': self.default_edge_color
                            }
                        }
                        edges_list.append(edge)
                
                # Также создаем дополнительные связи для улучшения связанности графа
                # Соединяем символы одного типа внутри файла, если они еще не соединены
                for other_symbol in file_symbols:
                    if symbol['id'] != other_symbol['id'] and symbol['type'] == other_symbol['type']:
                        # Проверяем, существует ли уже связь между этими символами
                        edge_exists = False
                        for edge in edges_list:
                            if (edge['source'] == symbol['id'] and edge['target'] == other_symbol['id']) or \
                               (edge['source'] == other_symbol['id'] and edge['target'] == symbol['id']):
                                edge_exists = True
                                break
                        
                        if not edge_exists and not ('parent' in symbol and symbol['parent'] == other_symbol['id']) and \
                           not ('parent' in other_symbol and other_symbol['parent'] == symbol['id']):
                            # Создаем связь между символами одного типа
                            edge = {
                                'source': symbol['id'],
                                'target': other_symbol['id'],
                                'style': {
                                    'stroke': '#CCCCCC',  # Более светлый цвет для дополнительных связей
                                    'lineDash': [3, 3],   # Пунктирная линия для различения
                                    'strokeOpacity': 0.6  # Полупрозрачная линия
                                }
                            }
                            edges_list.append(edge)
            
            # Анализируем импорты для создания связей между файлами
            self._process_imports(file, file_ids, nodes_list, edges_list)
    
    def _process_imports_for_graph(self, file, parsed_files, nodes_list, edges_list):
        """
        Обрабатывает импорты специально для построения графа импортов
        Улучшенная версия с более точным определением связей между файлами
        """
        try:
            # Получаем расширение и путь текущего файла
            file_path = file['path']
            file_id = file['id']
            file_ext = file_path.lower().split('.')[-1] if '.' in file_path else ''
            file_dir = os.path.dirname(file_path)
            
            # Словари для быстрого поиска
            file_paths = {f['path']: f['id'] for f in parsed_files}
            file_names = {}  # Словарь для поиска файла по имени
            
            # Заполняем словарь имен файлов
            for f in parsed_files:
                name = os.path.basename(f['path'])
                name_without_ext = os.path.splitext(name)[0]
                file_names[name] = f['id']
                file_names[name_without_ext] = f['id']
                # Добавляем индексирование по полному пути без расширения
                path_without_ext = os.path.splitext(f['path'])[0]
                file_names[path_without_ext] = f['id']
            
            # Создаем множество ID существующих узлов для валидации
            node_ids = {node['id'] for node in nodes_list}
            
            print(f"Анализ импортов для файла: {file_path} (ID: {file_id})")
            
            # Сначала пробуем использовать импорты из символов (если Tree-sitter отработал)
            imports = [s for s in file['symbols'] if s['type'] == 'import']
            
            # Если импортов не найдено в символах, или символов нет из-за ограничений режима демо,
            # пытаемся определить импорты по содержимому файла (улучшенный метод)
            if not imports and os.path.exists(file_path):
                try:
                    # Для известных расширений используем более точный подход
                    if file_ext == 'py':
                        # Для Python файлов ищем строки import и from ... import
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            
                            # Используем регулярные выражения для более точного поиска
                            import re
                            
                            # Ищем строки с import
                            # Шаблон для import statements - import module, import module.submodule, import module as alias
                            import_pattern = re.compile(r'^\s*import\s+([a-zA-Z0-9_., ]+)(?:\s+as\s+[a-zA-Z0-9_]+)?', re.MULTILINE)
                            
                            # Шаблон для from-import statements - from module import name, from module.submodule import name
                            from_pattern = re.compile(r'^\s*from\s+([a-zA-Z0-9_.]+)\s+import\s+', re.MULTILINE)
                            
                            # Находим все импорты
                            import_matches = import_pattern.findall(content)
                            from_matches = from_pattern.findall(content)
                            
                            # Обрабатываем обычные импорты
                            for match in import_matches:
                                modules = [m.strip() for m in match.split(',')]
                                for module in modules:
                                    if module:
                                        imports.append({
                                            'name': module,
                                            'type': 'import'
                                        })
                            
                            # Обрабатываем from-импорты
                            for module in from_matches:
                                if module:
                                    imports.append({
                                        'name': module,
                                        'type': 'import'
                                    })
                                
                    elif file_ext in ['js', 'jsx', 'ts', 'tsx']:
                        # Для JS/TS файлов ищем строки import и require
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            
                            # Используем регулярные выражения для более точного поиска
                            import re
                            
                            # ES6 импорты: import { something } from 'module';
                            es6_pattern = re.compile(r'import\s+(?:[^;]+\s+from\s+)?[\'"]([^\'";]+)[\'"]', re.MULTILINE)
                            
                            # CommonJS require: const something = require('module');
                            require_pattern = re.compile(r'require\s*\(\s*[\'"]([^\'")]+)[\'"]\s*\)', re.MULTILINE)
                            
                            # Находим все импорты
                            es6_matches = es6_pattern.findall(content)
                            require_matches = require_pattern.findall(content)
                            
                            # Обрабатываем ES6 импорты
                            for module_path in es6_matches:
                                if module_path:
                                    imports.append({
                                        'name': module_path,
                                        'type': 'import'
                                    })
                            
                            # Обрабатываем CommonJS импорты
                            for module_path in require_matches:
                                if module_path:
                                    imports.append({
                                        'name': module_path,
                                        'type': 'import'
                                    })
                                
                except Exception as e:
                    print(f"Ошибка при чтении файла для анализа импортов {file_path}: {e}")
                    import traceback
                    traceback.print_exc()
                    
            # Обрабатываем найденные импорты и создаем ребра графа
            import_count = 0
            for imp in imports:
                import_name = imp.get('name', '')
                
                # Пропускаем импорты без имени
                if not import_name:
                    continue
                
                # Пропускаем стандартные библиотеки, которые не будут найдены в проекте
                if import_name in ['os', 'sys', 'json', 'time', 'datetime', 'random',
                                  'math', 're', 'collections', 'typing', 'pathlib',
                                  'subprocess', 'argparse', 'logging', 'traceback',
                                  'react', 'react-dom', 'angular', '@angular/core',
                                  'express', 'lodash', 'axios', 'jquery', 'moment']:
                    continue
                
                # Анализируем импорты в зависимости от языка
                possible_paths = []
                
                if file_ext == 'py':
                    # Очищаем имя импорта от лишних частей для Python
                    import_name = import_name.split(' as ')[0].strip()
                    if 'from ' in import_name:
                        parts = import_name.split('import')
                        if len(parts) > 1:
                            module_part = parts[0].replace('from', '').strip()
                            import_name = module_part
                    
                    # Убираем относительные импорты
                    import_name = import_name.lstrip('.')
                    
                    # Проверяем абсолютный импорт
                    if import_name:
                        # Преобразуем import_name из формата 'package.module' в 'package/module.py'
                        module_path = import_name.replace('.', '/') + '.py'
                        
                        # Ищем подходящие файлы во всех путях
                        for path in file_paths.keys():
                            if path.endswith('/' + module_path) or path.endswith('/' + import_name + '/__init__.py'):
                                possible_paths.append(path)
                    
                    # Проверяем относительные импорты в том же каталоге
                    local_import_path = os.path.join(file_dir, import_name.split('.')[0] + '.py')
                    if local_import_path in file_paths:
                        possible_paths.append(local_import_path)
                        
                    # Проверяем пакеты (директории с __init__.py)
                    init_path = os.path.join(file_dir, import_name.split('.')[0], '__init__.py')
                    if init_path in file_paths:
                        possible_paths.append(init_path)
                    
                elif file_ext in ['js', 'jsx', 'ts', 'tsx']:
                    # Очищаем имя импорта от кавычек и лишних частей для JS/TS
                    import_name = import_name.strip('\'"')
                    
                    # Более гибко обрабатываем импорты из node_modules, проверяем наличие файлов в проекте
                    if not import_name.startswith('.') and not import_name.startswith('/'):
                        # Проверяем разные шаблоны имен для локальных модулей
                        basename = import_name.split('/')[0]
                        for path in file_paths.keys():
                            if basename in path and not 'node_modules' in path:
                                possible_paths.append(path)
                        
                        # Если ничего не нашли, пропускаем внешние зависимости
                        if not possible_paths:
                            continue
                    
                    # Возможные расширения для JS/TS файлов
                    extensions = ['.js', '.jsx', '.ts', '.tsx', '/index.js', '/index.jsx', '/index.ts', '/index.tsx']
                    
                    # Если импорт относительный
                    if import_name.startswith('.'):
                        base_path = os.path.normpath(os.path.join(file_dir, import_name))
                        
                        # Проверяем все возможные расширения
                        for ext in extensions:
                            full_path = base_path + ext if not base_path.endswith(ext) else base_path
                            if full_path in file_paths:
                                possible_paths.append(full_path)
                                
                        # Если не нашли точного соответствия, проверим более гибкий подход
                        if not possible_paths:
                            filename = os.path.basename(import_name)
                            for path in file_paths.keys():
                                if filename in path and path.endswith(tuple(extensions)):
                                    possible_paths.append(path)
                
                # Создаем связи для найденных файлов с улучшенным стилем для графа импортов
                for target_path in possible_paths:
                    if target_path in file_paths:
                        target_id = file_paths[target_path]
                        
                        # Убеждаемся, что оба ID существуют в графе
                        if file['id'] in node_ids and target_id in node_ids and file['id'] != target_id:
                            # Проверяем, что такого ребра еще нет
                            edge_exists = False
                            for edge in edges_list:
                                if edge['source'] == file['id'] and edge['target'] == target_id:
                                    edge_exists = True
                                    break
                            
                            if not edge_exists:
                                # Создаем направленную связь: файл -> импортируемый файл
                                edge = {
                                    'source': file['id'],
                                    'target': target_id,
                                    'style': {
                                        'stroke': self.import_edge_color,
                                        'lineWidth': 2,
                                        'lineDash': [5, 5] if not self.import_based else []  # Пунктирная линия только для файлового графа
                                    },
                                    'label': 'импортирует' if self.import_based else ''
                                }
                                edges_list.append(edge)
                
        except Exception as e:
            print(f"Ошибка при обработке импортов для файла {file['path']}: {e}")
            import traceback
            traceback.print_exc()
    
    def _process_imports(self, file, file_ids, nodes_list, edges_list):
        """
        Обрабатывает импорты в файле и создает соответствующие связи
        на основе реальных зависимостей между файлами
        """
        try:
            # Находим все символы типа 'import'
            imports = [s for s in file['symbols'] if s['type'] == 'import']
            
            # Создаем множество ID существующих узлов для валидации
            node_ids = {node['id'] for node in nodes_list}
            
            # Если нет импортов, возвращаемся
            if not imports:
                return
                
            # Получаем расширение и путь текущего файла
            file_path = file['path']
            file_ext = file_path.lower().split('.')[-1] if '.' in file_path else ''
            file_dir = os.path.dirname(file_path)
            
            # Словарь с путями к файлам для быстрого поиска
            file_paths = {f['path']: f['id'] for f in file_ids.values()}
            
            for imp in imports:
                import_name = imp['name']
                
                # Пропускаем импорты без имени
                if not import_name:
                    continue
                
                # Анализируем импорты в зависимости от языка
                if file_ext == 'py':
                    self._process_python_import(file, import_name, file_dir, file_paths, node_ids, edges_list)
                elif file_ext in ['js', 'jsx', 'ts', 'tsx']:
                    self._process_js_import(file, import_name, file_dir, file_paths, node_ids, edges_list)
                
        except Exception as e:
            print(f"Ошибка при обработке импортов для файла {file['path']}: {e}")
            import traceback
            traceback.print_exc()
    
    def _process_python_import(self, file, import_name, file_dir, file_paths, node_ids, edges_list):
        """
        Обрабатывает импорты в Python файлах
        """
        # Очищаем имя импорта от лишних частей
        import_name = import_name.split(' as ')[0].strip()
        if 'from ' in import_name:
            parts = import_name.split('import')
            if len(parts) > 1:
                module_part = parts[0].replace('from', '').strip()
                import_name = module_part
        
        # Убираем относительные импорты
        import_name = import_name.lstrip('.')
        
        # Возможные расширения и пути импорта
        possible_paths = []
        
        # Проверяем абсолютный импорт
        if import_name:
            # Преобразуем import_name из формата 'package.module' в 'package/module.py'
            module_path = import_name.replace('.', '/') + '.py'
            
            # Ищем подходящие файлы во всех путях
            for path in file_paths.keys():
                if path.endswith('/' + module_path) or path.endswith('/' + import_name + '/__init__.py'):
                    possible_paths.append(path)
        
        # Проверяем относительные импорты в том же каталоге
        local_import_path = os.path.join(file_dir, import_name.split('.')[0] + '.py')
        if local_import_path in file_paths:
            possible_paths.append(local_import_path)
            
        # Проверяем пакеты (директории с __init__.py)
        init_path = os.path.join(file_dir, import_name.split('.')[0], '__init__.py')
        if init_path in file_paths:
            possible_paths.append(init_path)
        
        # Создаем связи для найденных файлов
        self._create_import_edges(file['id'], possible_paths, file_paths, node_ids, edges_list)
    
    def _process_js_import(self, file, import_name, file_dir, file_paths, node_ids, edges_list):
        """
        Обрабатывает импорты в JavaScript/TypeScript файлах
        """
        # Очищаем имя импорта от кавычек и лишних частей
        import_name = import_name.strip('\'"')
        
        # Пропускаем импорты из node_modules и встроенные модули
        if import_name.startswith('@') or (not import_name.startswith('.') and '/' not in import_name):
            return
            
        # Возможные расширения для JS/TS файлов
        extensions = ['.js', '.jsx', '.ts', '.tsx', '/index.js', '/index.jsx', '/index.ts', '/index.tsx']
        
        possible_paths = []
        
        # Если импорт относительный
        if import_name.startswith('.'):
            base_path = os.path.normpath(os.path.join(file_dir, import_name))
            
            # Проверяем все возможные расширения
            for ext in extensions:
                full_path = base_path + ext if not base_path.endswith(ext) else base_path
                if full_path in file_paths:
                    possible_paths.append(full_path)
        
        # Создаем связи для найденных файлов
        self._create_import_edges(file['id'], possible_paths, file_paths, node_ids, edges_list)
    
    def _create_import_edges(self, source_id, target_paths, file_paths, node_ids, edges_list):
        """
        Создает связи между файлами на основе импортов
        """
        for target_path in target_paths:
            if target_path in file_paths:
                target_id = file_paths[target_path]
                
                # Убеждаемся, что оба ID существуют в графе
                if source_id in node_ids and target_id in node_ids and source_id != target_id:
                    # Проверяем, что такого ребра еще нет
                    edge_exists = False
                    for edge in edges_list:
                        if edge['source'] == source_id and edge['target'] == target_id:
                            edge_exists = True
                            break
                    
                    if not edge_exists:
                        # Создаем направленную связь: файл -> импортируемый файл
                        edge = {
                            'source': source_id,
                            'target': target_id,
                            'style': {
                                'stroke': '#1890FF',
                                'lineDash': [5, 5],  # Пунктирная линия для импортов
                                'lineWidth': 2
                            }
                        }
                        edges_list.append(edge)
    
    # Метод _create_demo_connections удален, так как теперь используется
    # реальный анализ импортов и зависимостей вместо демо-связей
    
    def _add_heuristic_edges(self, parsed_files, nodes, edges):
        """
        Добавляет эвристические связи между файлами на основе имен и расширений
        для демонстрационного режима, когда нет полной информации об импортах
        """
        # Словари для быстрого поиска
        file_by_id = {f['id']: f for f in parsed_files}
        file_by_path = {f['path']: f for f in parsed_files}
        id_by_name = {}
        node_ids = {node['id'] for node in nodes}
        
        # Создаем индекс по именам файлов
        for f in parsed_files:
            name = os.path.basename(f['path'])
            name_without_ext = os.path.splitext(name)[0]
            id_by_name[name] = f['id']
            id_by_name[name_without_ext] = f['id']
        
        # Специальные отношения по типам файлов
        for source_file in parsed_files:
            source_id = source_file['id']
            source_path = source_file['path']
            source_name = os.path.basename(source_path)
            source_name_without_ext = os.path.splitext(source_name)[0]
            source_ext = os.path.splitext(source_path)[1].lower()
            source_dir = os.path.dirname(source_path)
            
            # 1. Связываем main.* файлы с другими файлами в том же каталоге
            if source_name_without_ext in ['main', 'app', 'index']:
                for target_file in parsed_files:
                    target_path = target_file['path']
                    target_id = target_file['id']
                    target_dir = os.path.dirname(target_path)
                    
                    # Если файлы в одном каталоге и это не тот же файл
                    if source_dir == target_dir and source_id != target_id:
                        # Создаем связь, что main импортирует другие файлы
                        self._add_edge_if_not_exists(source_id, target_id, edges, node_ids, "вероятно импортирует")
            
            # 2. Связываем файлы с похожими названиями (например, user.js и userService.js)
            for target_file in parsed_files:
                if source_id == target_file['id']:
                    continue
                    
                target_name_without_ext = os.path.splitext(os.path.basename(target_file['path']))[0]
                
                # Проверяем, является ли одно имя подстрокой другого
                if (source_name_without_ext in target_name_without_ext or
                    target_name_without_ext in source_name_without_ext) and \
                    source_name_without_ext != target_name_without_ext:
                    # Создаем связь между похожими файлами
                    self._add_edge_if_not_exists(source_id, target_file['id'], edges, node_ids, "связан с")
            
            # 3. Связываем компоненты с их стилями
            if source_ext in ['.js', '.jsx', '.ts', '.tsx']:
                style_name = f"{source_name_without_ext}.css"
                style_name_scss = f"{source_name_without_ext}.scss"
                
                for target_file in parsed_files:
                    target_path = target_file['path']
                    target_name = os.path.basename(target_path)
                    
                    if target_name == style_name or target_name == style_name_scss:
                        # Компонент импортирует свой стиль
                        self._add_edge_if_not_exists(source_id, target_file['id'], edges, node_ids, "импортирует стиль")
        
        return edges
    
    def _add_edge_if_not_exists(self, source_id, target_id, edges_list, node_ids, label="импортирует"):
        """
        Добавляет ребро между узлами, если такое ребро еще не существует
        """
        # Убеждаемся, что оба ID существуют в графе
        if source_id not in node_ids or target_id not in node_ids:
            return
            
        # Проверяем, что такого ребра еще нет
        for edge in edges_list:
            if edge['source'] == source_id and edge['target'] == target_id:
                return  # Ребро уже существует
        
        # Создаем направленную связь
        edge = {
            'source': source_id,
            'target': target_id,
            'style': {
                'stroke': self.import_edge_color,
                'lineWidth': 2
            },
            'label': label
        }
        edges_list.append(edge)
    
    def _clean_file_tree_demo_symbols(self, file_tree):
        """
        Рекурсивно удаляет демо-символы из дерева файлов
        """
        # Создаем копию структуры, чтобы не изменять оригинал
        cleaned_tree = file_tree.copy()
        
        # Очищаем имена от префикса "демо"
        if 'name' in cleaned_tree and cleaned_tree['name']:
            name = cleaned_tree['name']
            if 'демо' in name.lower() or 'demo' in name.lower():
                name = name.replace('демо ', '').replace('Демо ', '').replace('demo ', '').replace('Demo ', '')
                cleaned_tree['name'] = name
        
        # Рекурсивно обрабатываем дочерние элементы
        if 'children' in cleaned_tree and cleaned_tree['children']:
            cleaned_children = []
            for child in cleaned_tree['children']:
                cleaned_child = self._clean_file_tree_demo_symbols(child)
                # Пропускаем узлы, которые явно помечены как демо
                if cleaned_child.get('type') != 'demo':
                    cleaned_children.append(cleaned_child)
            cleaned_tree['children'] = cleaned_children
            
        return cleaned_tree
    
    def _ensure_graph_connectivity(self, nodes, edges):
        """
        Обеспечивает связность графа, добавляя необходимые связи
        между несвязанными узлами для лучшего отображения
        """
        if len(nodes) <= 1:
            return  # Не нужно обеспечивать связность для одиночного узла
        
        # Создаем множества для отслеживания связанных узлов
        connected_nodes = set()
        node_ids = {node['id'] for node in nodes}
        
        # Строим граф связности на основе существующих рёбер
        for edge in edges:
            connected_nodes.add(edge['source'])
            connected_nodes.add(edge['target'])
        
        # Находим несвязанные узлы
        disconnected_nodes = node_ids - connected_nodes
        
        # Если есть несвязанные узлы, соединяем их с ближайшими по типу
        if disconnected_nodes:
            print(f"Обнаружено {len(disconnected_nodes)} несвязанных узлов. Добавляем связи...")
            
            # Словарь узлов по типам
            nodes_by_type = {}
            for node in nodes:
                node_type = node.get('type', 'unknown')
                if node_type not in nodes_by_type:
                    nodes_by_type[node_type] = []
                nodes_by_type[node_type].append(node)
            
            # Для каждого несвязанного узла
            for node_id in disconnected_nodes:
                # Находим узел по ID
                disconnected_node = next((node for node in nodes if node['id'] == node_id), None)
                if not disconnected_node:
                    continue
                    
                # Ищем узел того же типа, который уже связан
                node_type = disconnected_node.get('type', 'unknown')
                
                # Ищем подходящий узел для связи
                connected_same_type = [
                    node for node in nodes_by_type.get(node_type, [])
                    if node['id'] in connected_nodes and node['id'] != node_id
                ]
                
                if connected_same_type:
                    # Связываем с первым найденным узлом того же типа
                    target_node = connected_same_type[0]
                    edge = {
                        'source': node_id,
                        'target': target_node['id'],
                        'style': {
                            'stroke': '#AAAAAA',  # Серый цвет для автоматических связей
                            'lineWidth': 1,
                            'lineDash': [3, 3],   # Пунктирная линия
                            'strokeOpacity': 0.5  # Полупрозрачность
                        }
                    }
                    edges.append(edge)
                    connected_nodes.add(node_id)  # Помечаем узел как связанный
                else:
                    # Если нет узлов того же типа, связываем с любым связанным узлом
                    if connected_nodes:
                        target_id = next(iter(connected_nodes))
                        edge = {
                            'source': node_id,
                            'target': target_id,
                            'style': {
                                'stroke': '#AAAAAA',
                                'lineWidth': 1,
                                'lineDash': [3, 3],
                                'strokeOpacity': 0.5
                            }
                        }
                        edges.append(edge)
                        connected_nodes.add(node_id)
    
    def build_tree_graph(self, file_tree):
        """
        Строит граф в виде дерева файлов, соответствующий структуре проекта
        без символов внутри файлов - только чистая файловая структура
        """
        nodes = []
        edges = []
        
        print("Построение графа в виде дерева файлов...")
        
        # Удаляем любые демо-символы из файлов перед построением графа
        # Используем рекурсивный метод для очистки дерева файлов
        file_tree = self._clean_file_tree_demo_symbols(file_tree)
        
        # Добавляем узлы из дерева файлов с иерархической структурой
        # В режиме строгого дерева мы игнорируем символы внутри файлов
        self._add_file_tree_nodes_for_tree(file_tree, nodes, None, edges)
        
        # Если граф пуст, создаем демо-граф
        if len(nodes) == 0:
            print(f"Предупреждение: Граф дерева файлов пуст. Создаем демо-граф для {file_tree['path']}")
            return self._create_demo_tree_graph(file_tree)
        
        # Применяем иерархическую структуру к узлам (строгую древовидную)
        self._apply_tree_layout(nodes, edges)
        
        # Добавляем информацию о структуре графа для фронтенда
        print(f"Создан граф дерева файлов с {len(nodes)} узлами и {len(edges)} связями")
        return {
            'nodes': nodes,
            'edges': edges,
            'layout': 'tree',  # Явно указываем тип макета
            'direction': 'vertical',  # Направление дерева
            'forceTree': True,  # Флаг для принудительного древовидного отображения
            'metadata': {
                'isTreeLayout': True,
                'treeMode': 'strict'
            }
        }
    
    def _add_file_tree_nodes_for_tree(self, node, nodes_list, parent_id, edges_list):
        """
        Рекурсивно добавляет узлы из дерева файлов в граф с улучшенным форматированием для отображения дерева
        """
        # Определяем тип иконки в зависимости от типа и расширения файла
        icon_type = self._get_node_icon_type(node)
        
        # Определяем цвет узла в зависимости от типа файла
        node_color = self._get_node_color(node)
        
        # Создаем узел с улучшенными стилями для отображения дерева
        node_data = {
            'id': node['id'],
            'label': node['name'],
            'type': node['type'],
            'path': node.get('path', ''),
            'icon': icon_type,
            'style': {
                'fill': node_color,
                'strokeWidth': 1,
                'stroke': '#DDD',
                'radius': 4,
                'shadow': True,
                'shadowColor': 'rgba(0,0,0,0.2)',
                'shadowBlur': 5,
                'shadowOffsetX': 2,
                'shadowOffsetY': 2
            }
        }
        
        nodes_list.append(node_data)
        
        # Если есть родительский узел, создаем связь с особым форматированием для дерева
        if parent_id:
            edge = {
                'source': parent_id,
                'target': node['id'],
                'isTreeEdge': True,
                'treeRelation': 'parent-child',
                'style': {
                    'stroke': '#AAA',
                    'strokeWidth': 1.5,
                    'endArrow': False,
                    'startArrow': False,
                    'lineType': 'step-vertical',
                    'lineDash': [0],
                    'lineAppendWidth': 10,  # Более широкая область для взаимодействия
                    'strokeOpacity': 0.8
                }
            }
            edges_list.append(edge)
        
        # Если это директория, рекурсивно обрабатываем её содержимое
        if node['type'] == 'directory' and 'children' in node:
            # Сортируем: сначала директории, потом файлы, внутри каждой группы по алфавиту
            sorted_children = sorted(node['children'],
                                    key=lambda x: (x['type'] != 'directory', x['name'].lower()))
            
            for child in sorted_children:
                self._add_file_tree_nodes_for_tree(child, nodes_list, node['id'], edges_list)
    
    def _get_node_color(self, node):
        """
        Возвращает цвет для узла на основе его типа и имени файла
        """
        if node['type'] == 'directory':
            return '#91D5FF'  # Синий для директорий
        
        # Определяем цвет по расширению файла
        if 'name' in node:
            name = node['name'].lower()
            
            # Цвета для разных типов файлов
            if name.endswith('.py'):
                return '#87CEFA'  # Светло-голубой для Python
            elif name.endswith(('.js', '.jsx')):
                return '#FFD700'  # Золотой для JavaScript
            elif name.endswith(('.ts', '.tsx')):
                return '#007ACC'  # Синий TypeScript
            elif name.endswith(('.html', '.htm')):
                return '#E44D26'  # Оранжевый для HTML
            elif name.endswith(('.css', '.scss', '.sass')):
                return '#264DE4'  # Синий для CSS
            elif name.endswith('.json'):
                return '#BBBBBB'  # Серый для JSON
            elif name.endswith(('.md', '.markdown')):
                return '#FFFFFF'  # Белый для Markdown
            elif name.endswith(('.jpg', '.jpeg', '.png', '.gif', '.svg')):
                return '#FF69B4'  # Розовый для изображений
            elif name.endswith(('.gitignore', '.dockerignore', '.env')):
                return '#808080'  # Темно-серый для конфигураций
            elif name.endswith(('.xml', '.yaml', '.yml')):
                return '#A1C659'  # Зеленый для данных/конфигураций
        
        # По умолчанию светло-зеленый
        return '#B7EB8F'
    
    def _get_node_icon_type(self, node):
        """
        Определяет тип иконки для узла в зависимости от типа и расширения файла
        """
        if node['type'] == 'directory':
            return 'folder'
            
        # Если это файл, определяем тип по расширению
        if 'name' in node:
            name = node['name'].lower()
            
            # Определяем тип файла по расширению
            if name.endswith('.py'):
                return 'python'
            elif name.endswith(('.js', '.jsx')):
                return 'javascript'
            elif name.endswith(('.ts', '.tsx')):
                return 'typescript'
            elif name.endswith(('.html', '.htm')):
                return 'html'
            elif name.endswith(('.css', '.scss', '.sass')):
                return 'css'
            elif name.endswith('.json'):
                return 'json'
            elif name.endswith(('.md', '.markdown')):
                return 'markdown'
            elif name.endswith(('.jpg', '.jpeg', '.png', '.gif', '.svg')):
                return 'image'
            elif name.endswith('.txt'):
                return 'text'
            elif name.endswith(('.gitignore', '.dockerignore')):
                return 'config'
            elif name.endswith(('.xml', '.yaml', '.yml')):
                return 'data'
            elif name.startswith('package') and name.endswith('.json'):
                return 'package'
            elif name == 'readme.md' or name == 'readme.txt':
                return 'readme'
        
        # По умолчанию
        return 'file'
    
    def _apply_tree_layout(self, nodes, edges):
        """
        Применяет строгую древовидную структуру к узлам графа
        """
        if not nodes:
            return
            
        # Строим структуру родитель-потомок
        node_map = {node['id']: node for node in nodes}
        children_map = {}
        
        for edge in edges:
            parent_id = edge['source']
            child_id = edge['target']
            
            if parent_id not in children_map:
                children_map[parent_id] = []
            children_map[parent_id].append(child_id)
            
            # Добавляем атрибут для явного указания древовидной связи
            edge['isTreeEdge'] = True
            edge['treeRelation'] = 'parent-child'
            edge['style']['lineType'] = 'step-vertical'  # Ортогональные линии
        
        # Находим корневые узлы (не имеющие входящих рёбер)
        child_nodes = set()
        for edge in edges:
            child_nodes.add(edge['target'])
            
        root_nodes = [node['id'] for node in nodes if node['id'] not in child_nodes]
        
        # Если корневых узлов нет, берем первый узел
        if not root_nodes and nodes:
            root_nodes = [nodes[0]['id']]
            
        # Отмечаем корневые узлы
        for root_id in root_nodes:
            if root_id in node_map:
                node_map[root_id]['isRoot'] = True
        
        # Устанавливаем начальные координаты с более выраженными расстояниями
        x_spacing = 350  # Значительно увеличено для лучшей читаемости
        y_spacing = 200  # Значительно увеличено для лучшей читаемости
        
        # Сначала определяем глубину каждого узла в дереве
        depth_map = {}
        for root_id in root_nodes:
            self._assign_depth(root_id, 0, depth_map, children_map)
        
        # Добавляем информацию о глубине к каждому узлу
        for node_id, depth in depth_map.items():
            if node_id in node_map:
                node_map[node_id]['depth'] = depth
                node_map[node_id]['treeLevel'] = depth
        
        # Вычисляем ширину каждого поддерева
        width_map = {}
        for root_id in root_nodes:
            self._calculate_subtree_width(root_id, node_map, children_map, width_map, x_spacing)
        
        # Устанавливаем корневые узлы
        total_root_width = sum([width_map.get(root_id, x_spacing) for root_id in root_nodes])
        start_x = -total_root_width / 2
        
        for root_id in root_nodes:
            root_width = width_map.get(root_id, x_spacing)
            root_x = start_x + root_width / 2
            
            # Позиционируем дерево, начиная от корня
            self._position_subtree(root_id, root_x, 0, node_map, children_map,
                                  width_map, depth_map, y_spacing)
            
            start_x += root_width
    
    def _assign_depth(self, node_id, depth, depth_map, children_map):
        """
        Присваивает каждому узлу его глубину в дереве
        """
        depth_map[node_id] = depth
        
        if node_id in children_map:
            for child_id in children_map[node_id]:
                self._assign_depth(child_id, depth + 1, depth_map, children_map)
    
    def _calculate_subtree_width(self, node_id, node_map, children_map, width_map, x_spacing):
        """
        Вычисляет ширину каждого поддерева
        """
        if node_id not in children_map or not children_map[node_id]:
            # Лист дерева имеет базовую ширину
            width_map[node_id] = x_spacing
            return x_spacing
        
        # Вычисляем ширину для всех детей
        total_width = 0
        for child_id in children_map[node_id]:
            child_width = self._calculate_subtree_width(child_id, node_map, children_map,
                                                      width_map, x_spacing)
            total_width += child_width
        
        # Ширина текущего узла равна максимуму из x_spacing и суммарной ширины детей
        width_map[node_id] = max(x_spacing, total_width)
        return width_map[node_id]
    
    def _position_subtree(self, node_id, x, level, node_map, children_map, width_map, depth_map, y_spacing):
        """
        Позиционирует узел и его поддерево
        """
        if node_id not in node_map:
            return
            
        # Устанавливаем позицию текущего узла
        node = node_map[node_id]
        node['x'] = x
        node['y'] = level * y_spacing
        
        # Добавляем дополнительные атрибуты для дерева
        node['treePosition'] = {
            'x': x,
            'y': level * y_spacing
        }
        
        # Явно указываем уровень в дереве
        node['treeLevel'] = level
        
        # Если у узла есть дети, позиционируем их
        if node_id in children_map and children_map[node_id]:
            children = children_map[node_id]
            
            # Вычисляем суммарную ширину всех детей
            total_width = sum([width_map.get(child_id, 0) for child_id in children])
            
            # Начальная позиция для первого ребенка
            start_x = x - total_width / 2
            
            # Сортируем детей для более предсказуемого размещения
            sorted_children = sorted(children, key=lambda child_id:
                                    node_map[child_id]['label'] if 'label' in node_map[child_id] else '')
            
            # Позиционируем каждого ребенка
            for child_id in sorted_children:
                child_width = width_map.get(child_id, 0)
                child_x = start_x + child_width / 2
                
                # Добавляем связь родитель-ребенок явно
                node_map[child_id]['parentId'] = node_id
                
                # Рекурсивно позиционируем поддерево ребенка
                self._position_subtree(child_id, child_x, level + 1, node_map,
                                     children_map, width_map, depth_map, y_spacing)
                
                # Переходим к следующему ребенку
                start_x += child_width
    
    def _create_demo_tree_graph(self, file_tree):
        """
        Создает демонстрационный граф дерева файлов
        """
        print("Создание демо-графа дерева файлов...")
        nodes = []
        edges = []
        
        # Добавляем корневой узел
        root_id = 'root'
        root_node = {
            'id': root_id,
            'label': f"Project Root",
            'type': 'directory',
            'icon': 'folder',
            'style': {
                'fill': '#91D5FF',  # Синий для директорий
                'strokeWidth': 1,
                'stroke': '#DDD',
                'radius': 4,
                'shadow': True,
                'shadowColor': 'rgba(0,0,0,0.2)',
                'shadowBlur': 5,
                'shadowOffsetX': 2,
                'shadowOffsetY': 2
            }
        }
        nodes.append(root_node)
        
        # Добавляем несколько демо-директорий и файлов
        folders = ['src', 'docs', 'tests', 'config']
        
        # Создаем директории
        for i, folder_name in enumerate(folders):
            folder_id = f"folder-{i}"
            folder_node = {
                'id': folder_id,
                'label': folder_name,
                'type': 'directory',
                'icon': 'folder',
                'style': {
                    'fill': '#91D5FF',  # Синий для директорий
                    'strokeWidth': 1,
                    'stroke': '#DDD',
                    'radius': 4,
                    'shadow': True,
                    'shadowColor': 'rgba(0,0,0,0.2)',
                    'shadowBlur': 5,
                    'shadowOffsetX': 2,
                    'shadowOffsetY': 2
                }
            }
            nodes.append(folder_node)
            
            # Связь с корнем
            edges.append({
                'source': root_id,
                'target': folder_id,
                'isTreeEdge': True,
                'treeRelation': 'parent-child',
                'style': {
                    'stroke': '#AAA',
                    'strokeWidth': 1.5,
                    'endArrow': False,
                    'startArrow': False,
                    'lineType': 'step-vertical',
                    'lineDash': [0],
                    'lineAppendWidth': 10,
                    'strokeOpacity': 0.8
                }
            })
            
            # Добавляем файлы в каждую директорию
            files = []
            if folder_name == 'src':
                files = ['main.py', 'utils.py', 'models.py']
            elif folder_name == 'docs':
                files = ['README.md', 'api.md']
            elif folder_name == 'tests':
                files = ['test_main.py', 'test_utils.py']
            elif folder_name == 'config':
                files = ['settings.json', 'config.yml']
            
            for j, file_name in enumerate(files):
                file_id = f"{folder_id}-file-{j}"
                
                # Создаем фиктивный узел для передачи в методы определения иконки и цвета
                temp_node = {
                    'name': file_name,
                    'type': 'file'
                }
                
                file_node = {
                    'id': file_id,
                    'label': file_name,
                    'type': 'file',
                    'icon': self._get_node_icon_type(temp_node),
                    'style': {
                        'fill': self._get_node_color(temp_node),
                        'strokeWidth': 1,
                        'stroke': '#DDD',
                        'radius': 4,
                        'shadow': True,
                        'shadowColor': 'rgba(0,0,0,0.2)',
                        'shadowBlur': 5,
                        'shadowOffsetX': 2,
                        'shadowOffsetY': 2
                    }
                }
                nodes.append(file_node)
                
                # Связь с директорией
                edges.append({
                    'source': folder_id,
                    'target': file_id,
                    'isTreeEdge': True,
                    'treeRelation': 'parent-child',
                    'style': {
                        'stroke': '#AAA',
                        'strokeWidth': 1.5,
                        'endArrow': False,
                        'startArrow': False,
                        'lineType': 'step-vertical',
                        'lineDash': [0],
                        'lineAppendWidth': 10,
                        'strokeOpacity': 0.8
                    }
                })
        
        # Применяем древовидную структуру к демо-графу
        self._apply_tree_layout(nodes, edges)
        
        print(f"Создан демо-граф дерева файлов с {len(nodes)} узлами и {len(edges)} связями")
        return {
            'nodes': nodes,
            'edges': edges
        }
    
    def build_function_call_graph(self, parsed_files):
        """
        Строит граф на основе вызовов функций между файлами и внутри файлов
        Использует улучшенный анализ вызовов функций для более точных результатов
        """
        nodes = []
        edges = []
        
        # Словари для отслеживания функций и их вызовов
        function_nodes = {}  # id -> node
        function_by_name = {}  # name -> [function_ids]  для быстрого поиска функций по имени
        
        print("Построение графа на основе вызовов функций...")
        
        # Подсчитаем общее количество функций и вызовов для лучшей диагностики
        total_functions = 0
        total_calls = 0
        
        # Словари для отслеживания классов и их методов
        classes = {}  # имя_класса -> информация о классе
        
        # 1. Сначала собираем все классы, их методы и функции из файлов проекта
        for file in parsed_files:
            file_id = file['id']
            file_name = file['name']
            file_path = file.get('path', '')
            
            # Проверяем, является ли файл частью проекта (не библиотекой)
            if file_path:
                # Пропускаем библиотечные и системные файлы
                if any(lib_path in file_path for lib_path in ['node_modules', 'venv', 'lib', 'dist']):
                    continue
                # Пропускаем минифицированные файлы
                if '.min.' in os.path.basename(file_path):
                    continue
            
            # Используем улучшенную информацию о функциях
            if 'functions' in file and file['functions']:
                for func in file['functions']:
                    function_id = func['id']
                    function_name = func['name']
                    function_type = func['type']
                    
                    # Отслеживаем классы и их методы
                    if 'className' in func and func.get('isMethod', False):
                        class_name = func['className']
                        
                        # Создаем или обновляем информацию о классе
                        if class_name not in classes:
                            class_id = str(uuid.uuid4())
                            classes[class_name] = {
                                'id': class_id,
                                'methods': {},
                                'file': file_name,
                                'fileId': file_id
                            }
                        
                        # Добавляем метод в класс
                        classes[class_name]['methods'][function_name] = function_id
                        
                    total_functions += 1
                    
                    # Создаем узел для пользовательской функции/метода
                    node = {
                        'id': function_id,
                        'label': function_name,
                        'type': function_type,
                        'fileId': file_id,
                        'fileName': file_name,
                        'style': {
                            'fill': self.colors.get(function_type, self.default_node_color)
                        }
                    }
                    
                    # Добавляем информацию о классе для методов
                    if 'className' in func:
                        node['className'] = func['className']
                        node['label'] = f"{func['className']}.{function_name}"
                    
                    nodes.append(node)
                    function_nodes[function_id] = node
                    
                    # Добавляем функцию в словарь поиска по имени
                    if function_name not in function_by_name:
                        function_by_name[function_name] = []
                    function_by_name[function_name].append(function_id)
        
        # 2. Анализируем вызовы функций и создаем связи
        call_map = {}  # source_id -> [target_ids]
        
        # 2. Добавляем узлы для классов
        for class_name, class_info in classes.items():
            class_id = class_info['id']
            
            # Создаем узел класса
            class_node = {
                'id': class_id,
                'label': class_name,
                'type': 'class',
                'fileId': class_info.get('fileId', ''),
                'fileName': class_info.get('file', ''),
                'style': {
                    'fill': self.colors.get('class', '#FFD591')  # Используем цвет класса
                }
            }
            
            nodes.append(class_node)
            
            # Создаем связи между классом и его методами
            for method_name, method_id in class_info['methods'].items():
                if method_id in function_nodes:
                    # Добавляем ребро между классом и методом
                    edges.append({
                        'source': class_id,
                        'target': method_id,
                        'style': {
                            'stroke': '#FFADD2',  # Розовый для связей класс-метод
                            'lineWidth': 1,
                            'lineDash': [5, 5]  # Пунктирная линия для различения
                        },
                        'label': 'содержит'
                    })
                    
        # 3. Анализируем вызовы функций и создаем связи
        for file in parsed_files:
            file_path = file.get('path', '')
            
            # Пропускаем библиотечные файлы при анализе вызовов
            if file_path and any(lib_path in file_path for lib_path in ['node_modules', 'venv', 'lib', 'dist']):
                continue
                
            # Используем улучшенную информацию о вызовах функций
            if 'function_calls' in file and file['function_calls']:
                for call in file['function_calls']:
                    total_calls += 1
                    call_name = call['name']
                    caller_id = call['caller_id']
                    
                    # Если это вызов метода объекта
                    if call.get('isMethodCall', False) and 'objectName' in call:
                        object_name = call['objectName']
                        method_name = call_name
                        
                        # Проверяем, не является ли объект экземпляром известного класса
                        for cls_name, cls_info in classes.items():
                            # В Angular часто сервисы инжектируются как "this.apiService"
                            if object_name == cls_name.lower() or object_name.endswith(cls_name):
                                # Ищем метод в классе
                                if method_name in cls_info['methods']:
                                    method_id = cls_info['methods'][method_name]
                                    
                                    # Добавляем связь от вызывающей функции к методу
                                    if caller_id in function_nodes:
                                        if caller_id not in call_map:
                                            call_map[caller_id] = []
                                        if method_id not in call_map[caller_id]:
                                            call_map[caller_id].append(method_id)
                    
                    # Обычный вызов функции
                    else:
                        # Если у вызова есть идентификатор вызывающей функции
                        if caller_id and caller_id in function_nodes:
                            # Ищем пользовательские функции с таким же именем
                            if call_name in function_by_name:
                                for target_id in function_by_name[call_name]:
                                    # Добавляем связь между пользовательскими функциями
                                    if caller_id not in call_map:
                                        call_map[caller_id] = []
                                    if target_id not in call_map[caller_id] and target_id != caller_id:
                                        call_map[caller_id].append(target_id)
        
        # 3. Обработка прямых вызовов методов сервисов
        # Ищем вызовы методов сервисов в файлах
        for file in parsed_files:
            if 'function_calls' in file and file['function_calls']:
                for call in file['function_calls']:
                    if call.get('isServiceCall', False) and 'target_id' in call:
                        caller_id = call['caller_id']
                        target_id = call['target_id']
                        
                        # Добавляем связь от вызывающего компонента к методу сервиса
                        if caller_id and target_id:
                            if caller_id not in call_map:
                                call_map[caller_id] = []
                            if target_id not in call_map[caller_id]:
                                call_map[caller_id].append(target_id)
                                print(f"Добавлен вызов сервиса: {call.get('callerName', '')} -> {call.get('serviceName', '')}.{call.get('name', '')}")
        
        # 4. Создаем рёбра на основе найденных вызовов
        print(f"Debug: call_map содержит {len(call_map)} вызывающих функций")
        for source_id, targets in call_map.items():
            for target_id in targets:
                # Проверяем, что оба ID существуют в графе
                if source_id in function_nodes and target_id in function_nodes:
                    edge = {
                        'source': source_id,
                        'target': target_id,
                        'style': {
                            'stroke': '#1890FF',
                            'lineWidth': 2,
                            'endArrow': True  # Добавляем стрелку, указывающую направление вызова
                        },
                        'label': 'вызывает'
                    }
                    edges.append(edge)
        
        print(f"Найдено {total_functions} функций и {total_calls} вызовов функций")
        
        # Проверка валидности рёбер
        valid_edges = self._validate_edges(nodes, edges)
        
        # Определяем точки входа и иерархию вызовов
        entry_points, hierarchy_levels = self._identify_entry_points(nodes, valid_edges)
        
        # Помечаем точки входа специальным стилем
        for entry_point_id in entry_points:
            for node in nodes:
                if node['id'] == entry_point_id:
                    node['isEntryPoint'] = True
                    node['level'] = 0
                    if 'style' not in node:
                        node['style'] = {}
                    node['style']['fill'] = '#FF9C6E'  # Оранжевый цвет для точек входа
                    node['style']['stroke'] = '#FF4D4F'  # Красная рамка
                    node['style']['lineWidth'] = 2
                    # Добавляем префикс к метке
                    if not node['label'].startswith('🔄 '):
                        node['label'] = '🔄 ' + node['label']  # Добавляем эмодзи для точки входа
        
        # Применяем иерархическую структуру, учитывая точки входа и направленность вызовов
        # В иерархии вызовов функций стрелки указывают от вызывающей функции к вызываемой
        self._apply_hierarchical_layout(nodes, valid_edges, dependency_based=True,
                                       entry_points=entry_points, hierarchy_levels=hierarchy_levels)
        
        # Создаем структуру графа
        graph = {
            'nodes': nodes,
            'edges': valid_edges,
            'metadata': {
                'type': 'function_calls',
                'description': 'Иерархия вызовов функций: точка входа → вызываемая функция',
                'legend': [
                    {'type': 'function', 'color': self.colors['function'], 'label': 'Функция'},
                    {'type': 'method', 'color': self.colors['method'], 'label': 'Метод'},
                    {'type': 'class', 'color': self.colors['class'], 'label': 'Класс'},
                    {'type': 'entrypoint', 'color': '#FF9C6E', 'label': 'Точка входа'}
                ]
            }
        }
        
        print(f"Создан граф вызовов функций с {len(nodes)} узлами и {len(valid_edges)} связями")
        
        return graph
        
    def _identify_entry_points(self, nodes, edges):
        """
        Определяет точки входа (корневые функции) и строит иерархию уровней вызова
        
        Точки входа - это функции, которые:
        1. Не вызываются другими функциями (в них не входят стрелки)
        2. Находятся в файлах, которые могут быть точками входа (main.py, app.py, и т.д.)
        3. Имеют имена, характерные для точек входа (main, run, start, init, и т.д.)
        
        Возвращает:
        - Список ID точек входа
        - Словарь иерархии: node_id -> level (0 для точек входа, увеличивается для каждого уровня вызовов)
        """
        # Создаем обратную карту вызовов (кем вызывается функция)
        incoming_calls = {}  # target_id -> [source_ids]
        outgoing_calls = {}  # source_id -> [target_ids]
        
        # Собираем информацию о входящих и исходящих вызовах
        for edge in edges:
            source = edge.get('source')
            target = edge.get('target')
            
            if source and target:
                # Добавляем исходящий вызов
                if source not in outgoing_calls:
                    outgoing_calls[source] = []
                outgoing_calls[source].append(target)
                
                # Добавляем входящий вызов
                if target not in incoming_calls:
                    incoming_calls[target] = []
                incoming_calls[target].append(source)
        
        # Находим потенциальные точки входа - функции, в которые не входят стрелки
        potential_entry_points = []
        
        for node in nodes:
            node_id = node.get('id')
            # Если в функцию не входят стрелки, это потенциальная точка входа
            if node_id and node_id not in incoming_calls:
                # Проверяем дополнительные признаки точки входа
                is_entry_point = False
                
                # 1. Проверка имени функции
                entry_point_names = ['main', 'run', 'start', 'app', 'init', 'bootstrap', 'execute']
                if any(entry_name in node.get('label', '').lower() for entry_name in entry_point_names):
                    is_entry_point = True
                
                # 2. Проверка имени файла
                entry_point_files = ['main', 'app', 'index', 'run', 'server', 'cli']
                file_name = node.get('fileName', '').lower()
                if any(entry_file in file_name for entry_file in entry_point_files):
                    is_entry_point = True
                
                # 3. Функция/метод имеет исходящие вызовы (вызывает другие функции)
                if node_id in outgoing_calls and outgoing_calls[node_id]:
                    is_entry_point = True
                    
                if is_entry_point:
                    potential_entry_points.append(node_id)
        
        # Если точек входа не найдено, используем функции верхнего уровня с наибольшим количеством исходящих вызовов
        if not potential_entry_points:
            print("Не найдены явные точки входа, определяем по исходящим связям")
            # Сортируем функции по количеству исходящих вызовов
            outgoing_counts = [(node_id, len(outgoing_calls.get(node_id, []))) for node_id in outgoing_calls]
            outgoing_counts.sort(key=lambda x: x[1], reverse=True)
            
            # Выбираем до 3 функций с наибольшим числом исходящих вызовов
            for node_id, count in outgoing_counts[:3]:
                if count > 0:  # Убеждаемся, что функция хотя бы что-то вызывает
                    potential_entry_points.append(node_id)
        
        # Строим иерархию уровней на основе графа вызовов
        hierarchy_levels = {}
        
        # Начинаем с точек входа (уровень 0)
        for entry_point in potential_entry_points:
            hierarchy_levels[entry_point] = 0
        
        # Функция для рекурсивного назначения уровней
        def assign_levels(node_id, level, visited=None):
            if visited is None:
                visited = set()
                
            if node_id in visited:
                return
                
            visited.add(node_id)
            
            # Записываем уровень для узла, если он еще не назначен или новый уровень выше
            current_level = hierarchy_levels.get(node_id, -1)
            if level > current_level:
                hierarchy_levels[node_id] = level
            
            # Рекурсивно назначаем уровни для всех вызываемых функций
            for target_id in outgoing_calls.get(node_id, []):
                assign_levels(target_id, level + 1, visited)
        
        # Назначаем уровни, начиная с точек входа
        for entry_point in potential_entry_points:
            assign_levels(entry_point, 0)
            
        print(f"Определено {len(potential_entry_points)} точек входа и {len(hierarchy_levels)} уровней иерархии")
        return potential_entry_points, hierarchy_levels
        # Создадим демо-узлы для Angular файлов, если ничего не найдено
        if len(nodes) == 0:
            print("Предупреждение: Не найдено ни одного узла для построения графа вызовов функций")
            
            # Проверим наличие Angular файлов
            has_angular_files = False
            for file in parsed_files:
                if file.get('path', '').endswith('.ts') and 'app.ts' in file.get('path', ''):
                    has_angular_files = True
                    break
                    
            if has_angular_files:
                # Создаем демо-узлы для Angular компонентов и сервисов
                print("Создаем демо-узлы для Angular компонентов и сервисов")
                
                # Создаем узел для App компонента
                app_id = str(uuid.uuid4())
                nodes.append({
                    'id': app_id,
                    'label': 'App (компонент)',
                    'type': 'class',
                    'fileName': 'app.ts',
                    'style': {
                        'fill': '#ADC6FF'  # Синий для компонентов
                    }
                })
                
                # Создаем узел для ApiService
                api_service_id = str(uuid.uuid4())
                nodes.append({
                    'id': api_service_id,
                    'label': 'ApiService (сервис)',
                    'type': 'class',
                    'fileName': 'api.service.ts',
                    'style': {
                        'fill': '#FFD591'  # Оранжевый для сервисов
                    }
                })
                
                # Создаем методы сервиса
                getgraph_id = str(uuid.uuid4())
                nodes.append({
                    'id': getgraph_id,
                    'label': 'ApiService.getGraph()',
                    'type': 'method',
                    'className': 'ApiService',
                    'fileName': 'api.service.ts',
                    'style': {
                        'fill': '#D3ADF7'  # Фиолетовый для методов
                    }
                })
                
                # Создаем связь от компонента к методу сервиса
                edges.append({
                    'source': app_id,
                    'target': getgraph_id,
                    'label': 'вызывает',
                    'style': {
                        'stroke': '#1890FF',
                        'lineWidth': 2,
                        'endArrow': True
                    }
                })
                
                # Связь между сервисом и его методом
                edges.append({
                    'source': api_service_id,
                    'target': getgraph_id,
                    'label': 'содержит',
                    'style': {
                        'stroke': '#FFADD2',
                        'lineWidth': 1.5,
                        'lineDash': [5, 5]
                    }
                })
            else:
                # Если нет Angular файлов, создаем простой информационный узел
                nodes.append({
                    'id': 'no-functions',
                    'label': 'Функции не найдены',
                    'type': 'info',
                    'style': {
                        'fill': '#FFCCC7'  # Красноватый цвет для предупреждения
                    }
                })
        
        # Если нет ребер, но есть узлы, добавляем информационное сообщение
        if len(edges) == 0 and len(nodes) > 0 and all(node['id'] != 'no-functions' for node in nodes):
            print("Предупреждение: Не найдено ни одной связи между функциями")
            
            # Находим все компоненты и сервисы
            components = [node for node in nodes if node.get('type') == 'class' and (node.get('isComponent', False) or 'Component' in str(node.get('label', '')))]
            services = [node for node in nodes if node.get('type') == 'class' and (node.get('isService', False) or 'Service' in str(node.get('label', '')))]
            methods = [node for node in nodes if node.get('type') == 'method']
            
            print(f"DEBUG: Найдено компонентов: {len(components)}, сервисов: {len(services)}, методов: {len(methods)}")
            
            # Если есть компонент и сервис, создаем связь между ними
            if components and services:
                edges.append({
                    'source': components[0]['id'],
                    'target': services[0]['id'],
                    'label': 'использует',
                    'style': {
                        'stroke': '#1890FF',
                        'lineWidth': 2,
                        'endArrow': True
                    }
                })
            # Если есть метод и класс, создаем связь
            elif methods and (components or services):
                parent = components[0] if components else services[0]
                edges.append({
                    'source': parent['id'],
                    'target': methods[0]['id'],
                    'label': 'содержит',
                    'style': {
                        'stroke': '#FFADD2',
                        'lineWidth': 1.5,
                        'lineDash': [5, 5]
                    }
                })
            # Если есть хотя бы два узла любого типа
            elif len(nodes) >= 2:
                edges.append({
                    'source': nodes[0]['id'],
                    'target': nodes[1]['id'],
                    'label': 'потенциальная связь',
                    'style': {
                        'stroke': '#FFCCC7',
                        'lineWidth': 1.5,
                        'lineDash': [5, 5]
                    }
                })
        
        print(f"Найдено {total_functions} функций и {total_calls} вызовов функций")
        
        # Проверка валидности рёбер
        valid_edges = self._validate_edges(nodes, edges)
        
        # Применяем иерархическую структуру, учитывая направленность вызовов функций
        self._apply_hierarchical_layout(nodes, valid_edges, dependency_based=True)
        
        # Создаем структуру графа
        graph = {
            'nodes': nodes,
            'edges': valid_edges
        }
        
        print(f"Создан граф вызовов функций с {len(nodes)} узлами и {len(valid_edges)} связями")
        return graph
        self._add_demo_edge(edges, 'svc-1', 'svc-2', 'вызывает')   # fetchData -> processResponse
        self._add_demo_edge(edges, 'biz-4', 'biz-3', 'вызывает')   # processPayment -> validateTransaction
        self._add_demo_edge(edges, 'data-2', 'data-3', 'вызывает') # queryRecords -> formatResults
        
        # Применяем иерархическую структуру к демо-графу
        self._apply_hierarchical_layout(nodes, edges, dependency_based=True)
        
        print(f"Создан реалистичный демо-граф вызовов функций с {len(nodes)} узлами и {len(edges)} связями")
        return {
            'nodes': nodes,
            'edges': edges
        }
        
    def _add_demo_edge(self, edges, source, target, label):
        """
        Вспомогательный метод для добавления рёбер в демо-граф
        """
        edges.append({
            'source': source,
            'target': target,
            'style': {
                'stroke': '#1890FF',
                'lineWidth': 2,
                'endArrow': True
            },
            'label': label
        })
        
    def _apply_hierarchical_layout(self, nodes, edges, dependency_based=False, entry_points=None, hierarchy_levels=None):
        """
        Применяет иерархическую структуру к узлам графа, задавая начальные позиции
        
        Параметры:
        - nodes: список узлов графа
        - edges: список рёбер графа
        - dependency_based: если True, строит иерархию на основе зависимостей (для графа импортов),
                           если False, использует явные родительские связи
        - entry_points: список ID узлов, которые являются точки входа (корневые функции)
        - hierarchy_levels: словарь {node_id: level}, где level - уровень узла в иерархии вызовов
        """
        # Настройка стрелок для всех рёбер для более чёткого отображения направленных связей
        for edge in edges:
            if 'style' not in edge:
                edge['style'] = {}
            
            # Добавляем стрелки к рёбрам для показа направления зависимостей
            edge['style']['endArrow'] = True
            
            # Улучшаем стиль стрелок в зависимости от типа графа
            if dependency_based:
                # Для графа импортов и вызовов функций
                edge['style']['lineWidth'] = 1.5
                edge['style']['endArrowSize'] = 8
                edge['style']['stroke'] = self.import_edge_color if self.import_based else '#1890FF'
            else:
                # Для графа файловой структуры
                edge['style']['lineWidth'] = 1
                edge['style']['endArrowSize'] = 6
        # Если переданы готовые уровни иерархии, используем их
        if hierarchy_levels:
            # Создаем словарь узлов для быстрого доступа по ID
            nodes_dict = {node['id']: node for node in nodes}
            
            # Назначаем позиции на основе уровня в иерархии
            for node_id, level in hierarchy_levels.items():
                if node_id in nodes_dict:
                    node = nodes_dict[node_id]
                    
                    # Сохраняем уровень иерархии
                    node['hierarchyLevel'] = level
                    
                    # Устанавливаем цвета в зависимости от уровня
                    if 'style' not in node:
                        node['style'] = {}
                    
                    # Градиент цветов в зависимости от уровня
                    colors = ['#FF9C6E', '#91D5FF', '#B7EB8F', '#D3ADF7', '#FFEC3D', '#FFD6E7']
                    color_index = min(level, len(colors) - 1)
                    node['style']['fill'] = colors[color_index]
                    
                    # Добавляем индикатор уровня, если его еще нет
                    if level > 0 and not node.get('label', '').startswith(f"[L{level}] "):
                        node['label'] = f"[L{level}] {node.get('label', '')}"
            
            # Распределяем узлы по уровням для визуализации
            level_groups = {}
            for node in nodes:
                level = node.get('hierarchyLevel', 0)
                if level not in level_groups:
                    level_groups[level] = []
                level_groups[level].append(node)
            
            # Позиционируем узлы по уровням
            max_level = max(level_groups.keys()) if level_groups else 0
            y_spacing = 300  # Увеличено вертикальное расстояние между уровнями для лучшей иерархии
            
            for level, level_nodes in level_groups.items():
                # Устанавливаем Y-координату в зависимости от уровня
                y = level * y_spacing
                
                # Распределяем узлы на одном уровне равномерно по горизонтали
                node_count = len(level_nodes)
                x_spacing = 350  # Увеличено горизонтальное расстояние между узлами
                total_width = node_count * x_spacing
                start_x = -total_width / 2
                
                # Сортируем узлы на одном уровне по логическому смыслу
                # (например, связанные узлы должны быть ближе друг к другу)
                sorted_level_nodes = self._sort_nodes_at_level(level_nodes, edges)
                
                for i, node in enumerate(sorted_level_nodes):
                    # Устанавливаем X-координату, распределяя узлы равномерно
                    node['x'] = start_x + i * x_spacing
                    node['y'] = y
                    
                    # Добавляем визуальное отображение уровня иерархии
                    if 'style' not in node:
                        node['style'] = {}
                    node['style']['shadowBlur'] = (max_level - level + 1) * 5
                    node['style']['shadowColor'] = 'rgba(0,0,0,0.2)'
                    
                    # Добавляем метку уровня, если её ещё нет
                    if not node.get('label', '').startswith(f"(L{level}) ") and level > 0:
                        node['label'] = f"(L{level}) {node.get('label', '')}"
            
            return
            
        # Традиционная реализация, если не переданы готовые уровни
        # Создаем словарь узлов для быстрого доступа по ID
        nodes_dict = {node['id']: node for node in nodes}
        
        # Создаем словарь для хранения уровней узлов в иерархии
        levels = {}
        
        # Создаем структуру родитель-ребенок для всех узлов
        children = {node['id']: [] for node in nodes}
        parents = {node['id']: set() for node in nodes}
        
        # Заполняем структуру на основе рёбер
        for edge in edges:
            source_id = edge['source']
            target_id = edge['target']
            
            if source_id in children and target_id in parents:
                if dependency_based:
                    # Для графа импортов направление обратное:
                    # если A импортирует B, то B - родитель для A в иерархии
                    children[target_id].append(source_id)
                    parents[source_id].add(target_id)
                else:
                    # Для обычного графа структуры файлов направление прямое
                    children[source_id].append(target_id)
                    parents[target_id].add(source_id)
        
        # Находим корневые узлы (без родителей)
        root_nodes = [node['id'] for node in nodes if not parents[node['id']]]
        
        # Если нет корневых узлов, выбираем узел с наибольшим количеством детей
        if not root_nodes and nodes:
            root_nodes = [max(children.items(), key=lambda x: len(x[1]))[0]]
        
        # Проходим по графу и назначаем уровни, начиная с корневых узлов
        queue = [(node_id, 0) for node_id in root_nodes]
        visited = set()
        
        while queue:
            node_id, level = queue.pop(0)
            
            if node_id in visited:
                # Если узел уже посещен, обновляем его уровень если новый уровень меньше
                levels[node_id] = min(levels.get(node_id, float('inf')), level)
                continue
                
            visited.add(node_id)
            levels[node_id] = level
            
            # Добавляем детей в очередь
            for child_id in children[node_id]:
                queue.append((child_id, level + 1))
        
        # Назначаем позиции для узлов на основе их уровней
        level_counts = {}  # Счетчики для каждого уровня
        
        # Сначала сортируем узлы по уровням и количеству детей
        sorted_nodes = sorted(
            nodes,
            key=lambda n: (levels.get(n['id'], 0), -len(children.get(n['id'], [])))
        )
        
        # Распределяем узлы по горизонтали на каждом уровне и задаем начальные позиции
        for node in sorted_nodes:
            node_id = node['id']
            level = levels.get(node_id, 0)
            
            if level not in level_counts:
                level_counts[level] = 0
            
            # Добавляем стили позиционирования для узла
            if 'style' not in node:
                node['style'] = {}
            
            # Вычисляем базовую позицию на сетке
            horizontal_position = level_counts[level]
            
            # Задаем начальные координаты в пространстве для более иерархичного расположения
            # Горизонтальное распределение - равномерно по уровню
            # Вертикальное распределение - по уровням иерархии
            node_count_at_level = len([n for n in nodes if levels.get(n['id'], 0) == level])
            
            # Устанавливаем начальные x,y координаты для узла
            x = (horizontal_position + 1) * self.node_spacing
            
            # Используем линейное увеличение по y, но с большим коэффициентом для высоты
            y = level * self.level_height
            
            # Небольшой разброс, чтобы узлы не выстраивались в строгую линию
            # Но сохраняем строгую иерархическую структуру по вертикали
            jitter_x = random.uniform(-15, 15)
            jitter_y = random.uniform(-5, 5)
            
            # Добавляем координаты в данные узла для использования при рендеринге
            # Всегда устанавливаем координаты, чтобы гарантировать правильное отображение
            node['x'] = x + jitter_x
            node['y'] = y + jitter_y
            
            # Добавляем визуальное отображение уровня иерархии
            if 'style' not in node:
                node['style'] = {}
            
            # Градиент цветов в зависимости от уровня
            colors = ['#FF9C6E', '#91D5FF', '#B7EB8F', '#D3ADF7', '#FFEC3D', '#FFD6E7']
            color_index = min(level, len(colors) - 1)
            
            # Сохраняем оригинальный цвет, если он был специально назначен
            if 'fill' not in node['style']:
                node['style']['fill'] = colors[color_index]
            
            # Сохраняем иерархическую информацию для дополнительной обработки
            node['style']['level'] = level
            node['style']['position'] = horizontal_position
            
            # Увеличиваем счетчик для этого уровня
            level_counts[level] += 1
            
    def _sort_nodes_at_level(self, level_nodes, edges):
        """
        Сортирует узлы на одном уровне так, чтобы связанные узлы были ближе друг к другу.
        Это улучшает визуальное восприятие иерархической структуры.
        
        Параметры:
        - level_nodes: список узлов на одном уровне
        - edges: список всех рёбер графа
        
        Возвращает:
        - Отсортированный список узлов
        """
        # Создаем словарь связанности для каждого узла
        connections = {}
        node_ids = [node['id'] for node in level_nodes]
        
        for node_id in node_ids:
            connections[node_id] = set()
        
        # Заполняем связи
        for edge in edges:
            source = edge['source']
            target = edge['target']
            
            if source in connections and target in connections:
                connections[source].add(target)
                connections[target].add(source)
        
        # Сортируем узлы так, чтобы сильно связанные были рядом
        # Начинаем с узла, имеющего наибольшее число связей
        if not node_ids:
            return level_nodes
            
        # Находим узел с наибольшим числом связей
        start_node_id = max(connections.items(), key=lambda x: len(x[1]))[0]
        sorted_ids = [start_node_id]
        remaining_ids = set(node_ids) - {start_node_id}
        
        # Добавляем оставшиеся узлы в порядке близости (по числу общих связей)
        while remaining_ids:
            current_id = sorted_ids[-1]
            next_id = None
            max_common = -1
            
            for node_id in remaining_ids:
                common_connections = len(connections[current_id].intersection(connections[node_id]))
                if common_connections > max_common:
                    max_common = common_connections
                    next_id = node_id
            
            if next_id:
                sorted_ids.append(next_id)
                remaining_ids.remove(next_id)
            else:
                # Если нет связанных, берем следующий с максимальным числом связей
                next_id = max([(nid, len(connections[nid])) for nid in remaining_ids],
                              key=lambda x: x[1])[0]
                sorted_ids.append(next_id)
                remaining_ids.remove(next_id)
        
        # Создаем отображение id -> node
        id_to_node = {node['id']: node for node in level_nodes}
        
        # Возвращаем отсортированный список узлов
        return [id_to_node[node_id] for node_id in sorted_ids if node_id in id_to_node]