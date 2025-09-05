import random
import os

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
        
        # Флаг для определения типа графа (по файлам или по импортам)
        self.import_based = False
        
        # Параметры для иерархического отображения
        self.level_height = 400  # Вертикальное расстояние между уровнями (значительно увеличено для большей высоты графа)
        self.node_spacing = 250  # Горизонтальное расстояние между узлами
    
    def build_graph(self, file_tree, parsed_files, import_based=False):
        """
        Строит граф на основе дерева файлов и результатов парсинга
        
        Параметры:
        - file_tree: дерево файлов
        - parsed_files: результаты парсинга файлов
        - import_based: если True, строит граф на основе импортов,
                       если False, строит граф на основе структуры файлов
        """
        self.import_based = import_based
        
        if import_based:
            return self.build_import_based_graph(parsed_files)
        else:
            return self.build_file_based_graph(file_tree, parsed_files)
            
    def build_file_based_graph(self, file_tree, parsed_files):
        """
        Строит граф на основе структуры файлов с добавлением связей импортов
        """
        nodes = []
        edges = []
        
        # Добавляем узлы из дерева файлов
        self._add_file_tree_nodes(file_tree, nodes, None, edges)
        
        # Добавляем узлы для символов из файлов
        self._add_symbol_nodes(parsed_files, nodes, edges)
        
        # Если граф пустой или содержит только корневой узел, создаем демо-граф
        if len(nodes) <= 1:
            print(f"Предупреждение: Граф пуст или содержит только корневой узел. Создаем демо-граф для {file_tree['path']}")
            return self._create_demo_graph(file_tree)
        
        # Проверка валидности рёбер - удаление рёбер, которые ссылаются на несуществующие узлы
        valid_edges = self._validate_edges(nodes, edges)
        
        # Применяем иерархическую структуру к узлам (добавляем начальные позиции)
        self._apply_hierarchical_layout(nodes, valid_edges)
        
        # Создаем структуру графа для возврата на фронтенд
        graph = {
            'nodes': nodes,
            'edges': valid_edges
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
        self._apply_hierarchical_layout(nodes, valid_edges, dependency_based=True)
        
        # Создаем структуру графа
        graph = {
            'nodes': nodes,
            'edges': valid_edges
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
    
    def _add_symbol_nodes(self, parsed_files, nodes_list, edges_list):
        """
        Добавляет узлы для символов из файлов и создает связи между ними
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
            
            for symbol in file['symbols']:
                symbol_id = symbol['id']
                symbols_by_id[symbol_id] = symbol
                
                # Создаем узел для символа
                node = {
                    'id': symbol_id,
                    'label': symbol['name'],
                    'type': symbol['type'],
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
            
            # Добавляем связи между символами в файле (например, если функция находится внутри класса)
            for symbol in file['symbols']:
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
    
    def _apply_hierarchical_layout(self, nodes, edges, dependency_based=False):
        """
        Применяет иерархическую структуру к узлам графа, задавая начальные позиции
        
        Параметры:
        - nodes: список узлов графа
        - edges: список рёбер графа
        - dependency_based: если True, строит иерархию на основе зависимостей (для графа импортов),
                          если False, использует явные родительские связи
        """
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
            jitter_x = random.uniform(-5, 5)
            jitter_y = random.uniform(-5, 5)
            
            # Добавляем координаты в данные узла для использования при рендеринге
            # Всегда устанавливаем координаты, чтобы гарантировать правильное отображение
            node['x'] = x + jitter_x
            node['y'] = y + jitter_y
            
            # Сохраняем иерархическую информацию для дополнительной обработки
            node['style']['level'] = level
            node['style']['position'] = horizontal_position
            
            # Увеличиваем счетчик для этого уровня
            level_counts[level] += 1