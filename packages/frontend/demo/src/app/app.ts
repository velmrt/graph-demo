import {AfterViewInit, Component, ElementRef, inject, signal, ViewChild} from '@angular/core';
import {FormsModule} from '@angular/forms';
import {Graph} from '@antv/g6';
import {ApiService, GraphResponse} from './services/api.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [ FormsModule],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App implements AfterViewInit {
  @ViewChild('container') container: ElementRef | undefined = undefined;

  // Инжектируем API сервис
  private apiService = inject(ApiService);

  // Состояние компонента
  directory = signal('/Users/slavavysotskiy/projects/pars-demo/packages/frontend/demo/src');
  githubRepo = signal('');
  loading = signal(false);
  error = signal<string | null>(null);
  graphData = signal<any | null>(null);
  graphType = signal<'file' | 'import' | 'function_call'>('file');
  graph: Graph | null = null;
  
  // Метаданные графа и легенда
  graphMetadata = signal<any | null>(null);
  graphDescription = signal<string>('');

  ngAfterViewInit() {
    // Инициализируем граф без данных
    this.initGraph();
  }

  /**
   * Инициализация графа G6
   */
  initGraph() {
    if (!this.container) return;

    // Создаем граф с адаптивным размером
    const containerWidth = this.container.nativeElement.parentElement.clientWidth || 800;
    const containerHeight = window.innerHeight - 50 || 800;
    
    // Используем приведение типов для обхода ограничений типов G6
    this.graph = new Graph({
      container: this.container.nativeElement,
      width: containerWidth,
      height: containerHeight,
      behaviors: ['drag-canvas', 'zoom-canvas', 'drag-element'],
    } as any);

    // Если есть данные, отображаем их
    if (this.graphData()) {
      this.renderGraph(this.graphData());
    }
  }

  /**
   * Отображение графа на основе полученных данных
   */
  renderGraph(response: GraphResponse) {
    if (!this.graph || !response.success || !response.data) return;

    // Сохраняем метаданные графа, если они есть
    const metadata = (response.data.graph as any).metadata;
    if (metadata) {
      this.graphMetadata.set(metadata);
      this.graphDescription.set(metadata.description || '');
    }
    
    const graphData = response.data.graph;
    
    // Преобразуем данные для корректной отрисовки с учетом иерархии
    const nodes = graphData.nodes.map(node => {
      // Определяем форму и цвет узла в зависимости от типа графа и типа узла
      let nodeType = 'rect';
      let nodeSize = [180, 50];
      let nodeFill = '#C6E5FF';
      let nodeStroke = '#5B8FF9';
      let lineWidth = 1;
      let labelFontSize = 12;
      
      // Проверяем, есть ли в узле позиция в иерархии
      const hasHierarchyLevel = node.hierarchyLevel !== undefined ||
                               (node.style && node.style.level !== undefined);
      
      // Получаем уровень иерархии
      const hierarchyLevel = node.hierarchyLevel !== undefined ?
                            node.hierarchyLevel :
                            (node.style && node.style.level !== undefined ? node.style.level : 0);
                            
      // Используем метаданные для определения стилей
      if (response.data?.graphType === 'import') {
        // Для графа импортов все узлы - файлы
        nodeType = 'rect';
        nodeSize = [180, 40];

        // Цвета для разных типов файлов
        if (node.label.endsWith('.py')) {
          nodeFill = '#B7EB8F'; // Зеленый для Python
        } else if (node.label.endsWith('.js')) {
          nodeFill = '#FFD591'; // Оранжевый для JavaScript
        } else if (node.label.endsWith('.ts')) {
          nodeFill = '#ADC6FF'; // Синий для TypeScript
        } else {
          nodeFill = '#D3ADF7'; // Фиолетовый для других типов
        }
      } else if (response.data?.graphType === 'function_call') {
        // Для графа вызовов функций
        nodeType = 'rect';
        nodeSize = [180, 40];
        
        // Разные цвета для функций и методов
        if (node.type === 'function') {
          nodeFill = '#ADC6FF'; // Синий для функций
        } else if (node.type === 'method') {
          nodeFill = '#D3ADF7'; // Фиолетовый для методов
        } else if (node.type === 'function_call') {
          nodeFill = '#FFA39E'; // Красноватый для вызовов функций
          nodeType = 'diamond';
          nodeSize = [80, 80];
        } else {
          nodeFill = '#FFD591'; // Оранжевый для других типов
        }
        
        // Добавляем информацию о файле к метке, если она доступна
        if (node.fileName) {
          node.label = `${node.label} (${node.fileName})`;
        }
      } else {
        // Для файлового графа используем тип из данных
        if (node.type === 'directory') {
          nodeType = 'rect';
          nodeFill = '#91D5FF'; // Голубой для директорий
        } else if (node.type === 'file') {
          nodeType = 'rect';
          nodeFill = '#B7EB8F'; // Зеленый для файлов
        } else if (node.type === 'import') {
          nodeType = 'diamond';
          nodeFill = '#FFADD2'; // Розовый для импортов
          nodeSize = [80, 80];
        } else {
          nodeType = 'circle';
          nodeFill = '#C6E5FF'; // Светло-синий для остальных
          nodeSize = [60, 60];
        }
      }

      // Применяем пользовательские стили из данных, если они есть
      if (node.style) {
        if (node.style.fill) nodeFill = node.style.fill;
        if (node.style.stroke) nodeStroke = node.style.stroke;
        if (node.style.lineWidth) lineWidth = node.style.lineWidth;
      }
      
      // Повышаем визуальную значимость узлов верхних уровней
      if (hasHierarchyLevel) {
        // Больший размер и яркость для узлов верхних уровней
        const levelFactor = Math.max(1, 1.2 - hierarchyLevel * 0.1);
        nodeSize = [nodeSize[0] * levelFactor, nodeSize[1] * levelFactor];
        labelFontSize = 12 + (3 - Math.min(3, hierarchyLevel));
        lineWidth = 1 + (3 - Math.min(3, hierarchyLevel)) * 0.5;
      }

      // Сохраняем оригинальные координаты для иерархической структуры
      let x = node.x;
      let y = node.y;
      
      return {
        id: node.id,
        label: node.label || 'Без названия',
        type: nodeType,
        size: nodeSize,
        // Используем координаты из бэкенда, если они есть
        x: x !== undefined ? x : undefined,
        y: y !== undefined ? y : undefined,
        // Сохраняем информацию об иерархическом уровне
        hierarchyLevel: hierarchyLevel,
        style: {
          labelText: node.label,
          fill: nodeFill,
          stroke: nodeStroke,
          lineWidth: lineWidth,
          radius: 6,
          // Добавляем тень для визуального выделения уровня
          shadowColor: hasHierarchyLevel ? 'rgba(0,0,0,0.2)' : undefined,
          shadowBlur: hasHierarchyLevel ? (4 - Math.min(3, hierarchyLevel)) * 5 : undefined,
        },
        labelCfg: {
          position: 'center',
          style: {
            fontSize: labelFontSize,
            fill: '#000',
            fontWeight: hierarchyLevel === 0 ? 'bold' : 500,
          },
        },
      };
    });

    // Уничтожаем старый граф
    if (this.graph) {
      this.graph.destroy();
    }
    
    // Обрабатываем рёбра, применяя стили и направления
    const edges = graphData.edges.map(edge => {
      // Настраиваем стиль рёбер для наглядного отображения направления зависимостей
      const edgeStyle = edge.style || {};
      
      // Установка стрелок для всех рёбер
      edgeStyle.endArrow = edgeStyle.endArrow !== undefined ? edgeStyle.endArrow : true;
      edgeStyle.lineWidth = edgeStyle.lineWidth || 1.5;
      edgeStyle.stroke = edgeStyle.stroke || '#1890FF';
      edgeStyle.endArrowSize = edgeStyle.endArrowSize || 8;
      
      // Определяем тип ребра
      const edgeType = edge.isTreeEdge ? 'cubic-horizontal' : 'polyline';
      
      // Определяем подпись для ребра
      const label = edge.label || '';
      
      return {
        ...edge,
        type: edgeType,
        style: edgeStyle,
        label: label,
        labelCfg: {
          autoRotate: true,
          style: {
            fill: '#666',
            fontSize: 10,
          },
        }
      };
    });
    
    // Создаём новый граф с настройками в зависимости от типа графа
    // Для всех типов используем dagre (иерархический) макет, но с разными настройками
    const layoutConfig = {
      type: 'dagre', // Иерархический макет для всех типов графов
      rankdir: 'TB',  // Направление сверху вниз
      align: 'UL',    // Выравнивание
      nodesep: 80,    // Расстояние между узлами на одном уровне
      ranksep: 100,   // Расстояние между уровнями
      controlPoints: true,  // Добавляет точки контроля для плавных кривых
    };
    
    // Адаптируем размер графа к размеру контейнера
    const containerWidth = this.container!.nativeElement.parentElement.clientWidth || 800;
    const containerHeight = window.innerHeight - 50 || 800;

    // Используем приведение типов для обхода ограничений типов G6
    this.graph = new Graph({
      container: this.container!.nativeElement,
      width: containerWidth,
      height: containerHeight,
      behaviors: ['drag-canvas', 'zoom-canvas', 'drag-element'],
      layout: layoutConfig,
      data: {
        nodes,
        edges: edges,
      },
    } as any);
    this.graph.render();
    this.graph.fitView();

    console.log('Граф отрендерен с данными:', {
      nodes: nodes.length,
      edges: graphData.edges.length
    });
  }


  /**
   * Обработчик получения графа
   */
  fetchGraph() {
    const dir = this.directory();
    const graphType = this.graphType();

    if (!dir) {
      this.error.set('Необходимо указать путь к директории');
      return;
    }

    this.loading.set(true);
    this.error.set(null);

    this.apiService.getGraph(dir, graphType).subscribe({
      next: (response) => {
        this.loading.set(false);

        if (response.success && response.data) {
          this.graphData.set(response);
          this.renderGraph(response);
        } else {
          this.error.set(response.error || 'Ошибка при получении данных графа');
        }
      },
      error: (err) => {
        this.loading.set(false);
        this.error.set(`Ошибка запроса: ${err.message || 'Неизвестная ошибка'}`);
      }
    });
  }

  /**
   * Получение графа на основе GitHub репозитория
   */
  fetchGraphFromGitHub() {
    const repo = this.githubRepo();

    if (!repo) {
      this.error.set('Необходимо указать URL GitHub репозитория');
      return;
    }

    // Проверяем формат URL
    if (!repo.startsWith('https://github.com/') && !repo.startsWith('http://github.com/')) {
      this.error.set('Некорректный URL GitHub репозитория. Пример: https://github.com/username/repo');
      return;
    }

    this.loading.set(true);
    this.error.set(null);

    this.apiService.getGraphFromGitHub(repo, this.graphType()).subscribe({
      next: (response) => {
        this.loading.set(false);

        if (response.success && response.data) {
          this.graphData.set(response);
          this.renderGraph(response);
        } else {
          this.error.set(response.error || 'Ошибка при получении данных графа из GitHub');
        }
      },
      error: (err) => {
        this.loading.set(false);
        this.error.set(`Ошибка запроса: ${err.message || 'Неизвестная ошибка'}`);
      }
    });
  }

  /**
   * Проверка доступности API
   */
  checkApiHealth() {
    this.loading.set(true);
    this.error.set(null);

    this.apiService.checkHealth().subscribe({
      next: (response) => {
        this.loading.set(false);
        if (response.success) {
          alert(`API доступен! Версия: ${response.version}`);
        } else {
          this.error.set('API недоступен');
        }
      },
      error: (err) => {
        this.loading.set(false);
        this.error.set(`Ошибка при проверке API: ${err.message}`);
      }
    });
  }

  /**
   * Переключение типа графа и обновление данных
   */
  toggleGraphType() {
    // Циклически переключаем тип графа между тремя вариантами
    const currentType = this.graphType();
    let newType: 'file' | 'import' | 'function_call';
    
    if (currentType === 'file') {
      newType = 'import';
    } else if (currentType === 'import') {
      newType = 'function_call';
    } else {
      newType = 'file';
    }
    
    this.graphType.set(newType);

    // Если у нас уже есть данные, повторно запрашиваем граф с новым типом
    if (this.graphData()) {
      // Определяем, какой метод использовать в зависимости от текущего источника данных
      const currentData = this.graphData()?.data;

      if (currentData?.repoInfo) {
        // Если данные были получены из GitHub репозитория
        this.fetchGraphFromGitHub();
      } else {
        // Если данные были получены из локальной директории
        this.fetchGraph();
      }
    }
  }
}
