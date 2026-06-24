.PHONY: install ingest ui up down logs metrics clean

install:        ## Install deps into the current environment
	pip install -r requirements.txt

ingest:         ## Ingest policy docs (local run)
	python ingest.py

ui:             ## Run the Streamlit UI (local run)
	streamlit run app.py

up:             ## Build + start app, Prometheus, Grafana
	docker compose up --build

down:           ## Stop everything
	docker compose down

logs:           ## Tail app logs
	docker compose logs -f app

metrics:        ## Print the raw NexRAG metric names (verify Grafana queries)
	curl -s http://localhost:9464/metrics | grep -E '^# (HELP|TYPE) nexrag' || true

clean:          ## Remove local Chroma store
	rm -rf .nexrag data
