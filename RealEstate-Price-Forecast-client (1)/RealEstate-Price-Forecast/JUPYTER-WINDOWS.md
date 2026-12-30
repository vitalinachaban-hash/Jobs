# Прогнозування вартості нерухомості

Інструкція з запуску `RealEstate-Price-Forecast.ipynb` у JupyterLab на Windows.

## 1. Розпакуйте архів і перевірте Python

1. Натисніть правою кнопкою на `RealEstate-Price-Forecast-client.zip`, виберіть **Видобути все…** та відкрийте папку `RealEstate-Price-Forecast` усередині розпакованого каталогу.
2. Переконайтеся, що поруч є `RealEstate-Price-Forecast.ipynb`, `requirements-jupyter.txt` і папка `data`.
3. У Провіднику клацніть адресний рядок цієї папки, введіть `powershell` і натисніть Enter. Відкриється PowerShell у потрібній папці.
4. Виконайте `py -3.12 --version`. Якщо команда не знаходить Python 3.12, встановіть його за [інструкцією Python для Windows](https://docs.python.org/3.12/using/windows.html) і відкрийте нове вікно PowerShell.

## 2. Установіть JupyterLab і залежності

Виконайте в PowerShell із папки `RealEstate-Price-Forecast`:

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r .\requirements-jupyter.txt
```

Цей крок потрібен лише під час першого запуску в цій папці. Для завантаження пакетів потрібен інтернет. [Документація Python про віртуальні середовища](https://docs.python.org/3.12/library/venv.html) · [Встановлення JupyterLab](https://jupyter.org/install)

## 3. Запустіть JupyterLab і відкрийте ноутбук

```powershell
& .\.venv\Scripts\jupyter-lab.exe --port 8889
```

Залиште це вікно PowerShell відкритим. JupyterLab відкриється у браузері. Якщо вкладка не відкрилася, скопіюйте повну локальну адресу з PowerShell у браузер разом із параметром `token`, якщо його показано. Використайте порт із повідомлення PowerShell. [Документація з запуску JupyterLab](https://jupyterlab.readthedocs.io/en/stable/getting_started/starting.html)

У лівому файловому списку двічі клацніть `RealEstate-Price-Forecast.ipynb`. Якщо JupyterLab запропонує вибрати ядро, оберіть **Python 3 (ipykernel)**.

## 4. Запустіть ноутбук

1. У першій комірці коду залиште `TRAIN_MODELS = True` для нового навчання. Для швидкого перегляду готових результатів установіть `TRAIN_MODELS = False`.
2. У верхньому меню виберіть **Run → Run All Cells**. Зачекайте, поки виконання завершиться. Нове навчання може тривати кілька хвилин. Ollama та вебсервер для ноутбука не потрібні.
3. У блоці «Результати оцінювання» з’явиться порівняння моделей за MAE, RMSE, R² і MAPE, а також покриття номінального 80 % прогнозного інтервалу й похибка за ціновими сегментами. Нижче показано фактичні та прогнозовані ціни, похибки, важливість ознак і криву навчання.
4. Натисніть **Ctrl+S**, щоб зберегти ноутбук із видимими результатами. Під час нового навчання файли моделі, метрик і графіків створюються в тимчасовій папці ядра.
5. Щоб завершити роботу, поверніться до PowerShell, натисніть **Ctrl+C** і, якщо з’явиться запит, підтвердьте зупинку сервера.

## 5. Якщо ноутбук не запускається

- Якщо PowerShell не знаходить `requirements-jupyter.txt` або `.venv\Scripts\jupyter-lab.exe`, перевірте поточну папку командою `Get-Location` і повторіть установлення залежностей.
- Якщо ноутбук не знаходить проєкт, відкрийте JupyterLab із каталогу, у якому лежать ноутбук, `scripts` і `data`. Можна також вказати шлях у `PROJECT_OVERRIDE` у першій комірці, наприклад `r"C:\Courseworks\RealEstate-Price-Forecast"`.

## Матеріали курсової

- Презентація — `RealEstate-Price-Forecast.pptx`.
- Пояснювальна записка — `docs/zapiska/ZAPISKA.docx`.
- Дані — `data/california_housing.csv`.
- Готова модель і результати — `models/price_model.joblib` та `models/metrics.json`.

Джерело даних. [California Housing — документація scikit-learn](https://scikit-learn.org/stable/datasets/real_world.html#california-housing-dataset). CSV підготовлено з даних перепису Каліфорнії 1990 року через `fetch_california_housing`.
