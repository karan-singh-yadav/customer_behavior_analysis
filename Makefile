.PHONY: install pipeline pipeline-sql test notebook
install:
	pip install -r requirements.txt
pipeline:            ## Python stages only
	python -m behaviopredict.pipeline
pipeline-sql:        ## + PostgreSQL stage on a temporary embedded server
	python -m behaviopredict.pipeline --embedded
test:
	python -m pytest -q
notebook:
	jupyter nbconvert --to notebook --execute --inplace notebooks/Customer_Shopping_Behavior_Analysis.ipynb
