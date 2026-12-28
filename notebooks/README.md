# Presentation notebook

Open [Student_Stress_Platform_Presentation.ipynb](Student_Stress_Platform_Presentation.ipynb) in VS Code with the Jupyter extension, or JupyterLab.

Select the installed Windows Python environment that has Pandas, Matplotlib, nbformat, nbclient and ipykernel. Run the cells in order. The notebook finds the project root and validates the recorded analysis hashes. The live warehouse cell also requires WSL Ubuntu-24.04, the project interpreter and PostgreSQL.

The notebook covers data provenance, degree eligibility, measurement rules, database grains, warehouse verification, ETL recovery, recorded Airflow evidence, statistical methods, charts and dashboard demonstrations. Three charts and aggregate tables are saved in the executed notebook. Cells reuse existing project functions so the presentation follows the implemented system.

Airflow history shown in the notebook is explicitly labelled as captured evidence. Open the Airflow link for current state. The notebook's code performs read-only verification and aggregate analysis. Use the existing ETL and analysis launchers when you want to refresh the pipeline or statistical outputs.

Presentation tip: explain the difference between a student submission and an answer before showing the 4,247 submissions and the item-level results. Discuss study limitations alongside the results.

[Project home](../README.md)
