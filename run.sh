#!/bin/bash

# Цвета для вывода
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}=====================================${NC}"
echo -e "${GREEN}Запуск сервисов кода-визуализатора${NC}"
echo -e "${BLUE}=====================================${NC}"

# Устанавливаем зависимости и запускаем бэкенд в фоновом режиме
echo -e "${GREEN}Запуск Python бэкенда...${NC}"
cd packages/backend
echo -e "${BLUE}Установка зависимостей бэкенда...${NC}"
pip install -r requirements.txt
echo -e "${BLUE}Запуск бэкенда...${NC}"
python3 run.py &
BACKEND_PID=$!
cd ../..

# Даем время бэкенду запуститься
sleep 2

# Запускаем фронтенд
echo -e "${GREEN}Запуск Angular фронтенда...${NC}"
cd packages/frontend/demo
echo -e "${BLUE}Установка зависимостей фронтенда...${NC}"
npm install
echo -e "${BLUE}Запуск сервера разработки...${NC}"
# Запускаем Angular с явным указанием порта для соответствия CORS настройкам
npm start -- --port=4200

# Обработка завершения (по Ctrl+C)
function cleanup {
    echo -e "${RED}Завершение работы...${NC}"
    kill $BACKEND_PID
    exit 0
}

trap cleanup INT

# Ожидаем завершения процессов
wait