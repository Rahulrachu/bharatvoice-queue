.PHONY: run live test eval screenshot docker evidence
run:        ## Start demo (mock mode)
	python3 server.py
live:       ## Start with Sarvam live (needs SARVAM_API_KEY)
	SARVAM_API_KEY=$(SARVAM_API_KEY) python3 server.py
test:       ## Unit + API tests
	python3 -m unittest discover -s tests -v
eval:       ## Regenerate dataset + evaluation report
	python3 scripts/generate_dataset.py && python3 scripts/evaluate.py
screenshot: ## Render UI preview screenshot.png
	python3 scripts/make_screenshot.py
docker:     ## Build + run container
	docker compose up --build
evidence:   ## Regenerate evidence pack (derived readiness + hashes)
	python3 scripts/evidence_pack.py
