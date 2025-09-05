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
  graphType = signal<'file' | 'import'>('file'); // Добавляем тип графа
  graph: Graph | null = null;

  ngAfterViewInit() {
    // Инициализируем граф без данных
    this.initGraph();
  }

  /**
   * Инициализация графа G6
   */
  initGraph() {
    if (!this.container) return;

    this.graph = new Graph({
      container: this.container.nativeElement,
      width: 800,
      height: 2000,
      behaviors: ['drag-canvas', 'zoom-canvas', 'drag-element'],
    });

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

    const graphData = response.data.graph;

    // Преобразуем данные для корректной отрисовки
    const nodes = graphData.nodes.map(node => {
      const isDirectory = node.type === 'directory';

      // Определяем форму и цвет узла в зависимости от типа графа и типа узла
      let nodeType = 'rect';
      let nodeSize = [150, 50];
      let nodeFill = '#C6E5FF';

      // Определяем тип узла и его стиль на основе данных и типа графа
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

      return {
        id: node.id,
        label: node.label || 'Без названия',
        type: nodeType,
        size: nodeSize,
        style: {
          labelText: node.label,
          fill: nodeFill,
          stroke: '#5B8FF9',
          lineWidth: 1,
          radius: 6, // скругленные углы
        },
        labelCfg: {
          position: 'center',
          style: {
            fontSize: 14,
            fill: '#000',
            fontWeight: 500,
          },
        },
      };
    });

    // уничтожаем старый граф
    if (this.graph) {
      this.graph.destroy();
    }

    // создаём новый граф
    this.graph = new Graph({
      container: this.container!.nativeElement,
      width: 800,
      height: 600,
      behaviors: ['drag-canvas', 'zoom-canvas', 'drag-element'],
      layout: {
        type: 'force',
        preventOverlap: true,
        linkDistance: 120,
      },
      data: {
        nodes,
        edges: graphData.edges,
      },
    });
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
    // Переключаем тип графа
    const newType = this.graphType() === 'file' ? 'import' : 'file';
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
