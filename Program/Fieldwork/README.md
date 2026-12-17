# Fieldwork

Fieldwork is a maintenance operations application built with the Gluonix Designer project format, shared UI controls and Python’s SQLite library. It starts with 165,250 simulated records across six tables, including 60,000 work orders, 25,000 assets and 15,000 inventory parts. The lists display 16 records at a time.

## Run

From the Gluonix checkout, start either backend with the same project.

```powershell
python -B Program/Fieldwork/Main.py
python -B Program/Fieldwork/Main.py --base WB
```

Open `Program/Fieldwork/Main.py` in Designer to edit the eight screens or the two Python scripts. The layout is sized for a 1200 × 768 desktop viewport. The browser runtime serves the app on localhost.

The first run creates `Fieldwork.sqlite3` in `%LOCALAPPDATA%/Gluonix/Fieldwork` on Windows. Both modes use that database. Set the `FIELDWORK_DATA` environment variable to an absolute folder before launch to run a separate copy with its own data. Reports are saved as CSV files in that same folder on the host.

## Workflows

- In **Work orders**, use **New work order** and give the request a title and a site ID. Use **Sites**, **Assets** and **People** to look up reference IDs. Asset and assignee are optional. Select a saved row to edit it or change its status. Select a status filter and click **Search** to apply it.
- In **Inventory**, select a part. Enter a positive change for a receipt or a negative change for an issue, then add a reason. Each successful adjustment appears in **Activity** alongside new and updated work orders.
- In **Reports**, review monthly totals and select **Save CSV** to write the full report. In **Overview**, select a row under **Busiest sites** to jump to its facility record.

## Automated checks

Run these from the checkout. Use a new scratch directory for each invocation. The WB check uses Python Playwright and Microsoft Edge.

```powershell
python -Bu Test/T_Fieldwork.py Data Temp/Fieldwork_Data
python -Bu Test/T_Fieldwork.py TK Temp/Fieldwork_TK
python -Bu Test/T_Fieldwork.py WB Temp/Fieldwork_WB
```
