.PHONY: install format lint test run dashboard

# Nombre de tu entorno Conda
ENV_NAME = eval_env

install:
	@echo "Creando o actualizando el entorno Conda..."
	conda env update -f environment.yml --prune
	@echo "Instalando el paquete en modo local editable..."
	conda run -n $(ENV_NAME) pip install -e .
	@echo "\n¡Instalación completa!"

format:
	@echo "Formateando el código con Black..."
	conda run -n $(ENV_NAME) black gamescout/ tests/ app/

lint:
	@echo "Verificando estilo de código (límite de 100 caracteres) con Flake8..."
	conda run -n $(ENV_NAME) flake8 gamescout/ tests/ app/ --max-line-length=100
	@echo "Verificando el tipado estricto con MyPy..."
	conda run -n $(ENV_NAME) mypy gamescout/ tests/ app/ --ignore-missing-imports --explicit-package-bases

test:
	@echo "Ejecutando las pruebas unitarias con Pytest..."
	conda run -n $(ENV_NAME) pytest tests/ -v

run:
	@echo "Iniciando la ejecución principal del proyecto..."
	conda run -n $(ENV_NAME) python -m gamescout.main

dashboard:
	@echo "Iniciando el dashboard con Streamlit..."
	conda run -n $(ENV_NAME) streamlit run app/dashboard.py