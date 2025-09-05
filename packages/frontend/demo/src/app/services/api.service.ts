import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface GraphResponse {
  success: boolean;
  data?: {
    fileTree: any;
    parsedFiles: any[];
    graph: {
      nodes: any[];
      edges: any[];
    };
    graphType?: 'file' | 'import'; // Тип графа: по файлам или по импортам
  };
  error?: string;
}

@Injectable({
  providedIn: 'root'
})
export class ApiService {
  private apiUrl = 'http://localhost:3001/api';

  constructor(private http: HttpClient) {}

  /**
   * Проверяет доступность API
   */
  checkHealth(): Observable<any> {
    return this.http.get(`${this.apiUrl}/health`);
  }

  /**
   * Получает данные графа для указанной директории
   * @param directory Путь к директории для анализа
   */
  getGraph(directory: string, graphType: 'file' | 'import' = 'file'): Observable<GraphResponse> {
    return this.http.post<GraphResponse>(`${this.apiUrl}/graph`, { directory, graph_type: graphType });
  }
  
  /**
   * Получает данные графа для указанного GitHub репозитория
   * @param repoUrl URL GitHub репозитория
   */
  getGraphFromGitHub(repoUrl: string, graphType: 'file' | 'import' = 'file'): Observable<GraphResponse> {
    return this.http.post<GraphResponse>(`${this.apiUrl}/github-graph`, { repoUrl, graph_type: graphType });
  }

  /**
   * Получает дерево файлов для указанной директории
   * @param directory Путь к директории для анализа
   */
  parseDirectory(directory: string): Observable<any> {
    return this.http.post(`${this.apiUrl}/parse`, { directory });
  }

  /**
   * Получает информацию о конкретном файле
   * @param filePath Путь к файлу
   */
  getFileInfo(filePath: string): Observable<any> {
    return this.http.post(`${this.apiUrl}/file`, { filePath });
  }
}