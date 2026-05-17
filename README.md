# Google Patents PDF Downloader

Download patents as PDF documents from [Google Patents](https://patents.google.com)


## Installation

You can install the development version from [GitHub](https://github.com/) with:

``` python
pip install git+https://github.com/lorenzbr/GooglePatentsPdfDownloader.git
```

Please make sure you have [Google Chrome](https://www.google.com/chrome/) and the corresponding chromedriver.exe (see [here](https://chromedriver.chromium.org/downloads)) installed to access the website using Selenium.


## Run GooglePatentsPdfDownloader

```
python -m GooglePatentsPdfDownloader
  patent      Patent number(s) to be downloaded

optional arguments:
  --driver    Path and file name of the Chrome driver exe
  --brave     Switch application from Google Chrome to Brave.
  --output    An output path where documents are saved. Default ./pdf
  --time      Waiting time in seconds for each request.
  --rm-kind   A list containing the patent kind codes which should be removed from patent numbers
```

## Examples
Download a single patent to the current working directory (not found w/ kind code).
```bash
python -m GooglePatentsPdfDownloader US4405829A1 --rm_kind A1
python -m GooglePatentsPdfDownloader EP0551921B1
```
Download multiple patents using a list of inputs to directory ./patents.
```bash
python -m GooglePatentsPdfDownloader US4405829 EP0551921B1 --output "./patents"
```
With Brave browser download multiple patents using a txt file to director ./pdf.
```bash
python -m GooglePatentsPdfDownloader docs/data/patents.txt --brave
```

## Examples (modular)
```python
from GooglePatentsPdfDownloader import PatentDownloader
patent_downloader = PatentDownloader(chrome_driver='chromedriver.exe', brave=True)

# Download a single patent to the current working directory (not found w/ kind code)
patent_downloader.download(patent="US4405829A1", remove_kind_codes=['A1'])
patent_downloader.download(patent="EP0551921B1")


# Download multiple patents using a list of inputs to the current working directory
patent_downloader.download(
    patent=["US4405829A1", "EP0551921B1", "EP1304824B1"],
    output_path="./pdf_files",
    remove_kind_codes=["A1"]
)

# Download multiple patents using a txt file to the current working directory
patent_downloader.download(
    patent="docs/data/patents.txt", 
    output_path="",
    remove_kind_codes=["A1"]
)
```

## License

This repository is licensed under the MIT license.

See [here](https://github.com/lorenzbr/GooglePatentsPdfDownloader/blob/master/LICENSE) for further information.

---

## 使用說明 (Usage Guide - Chinese)

這個程式提供兩種主要使用方式：**命令列 (CLI)** 以及 **Python 模組 (Modular)**。

### 1. 使用命令列 (CLI) 執行
直接在終端機（如 PowerShell 或 CMD）輸入指令。

*   **下載單個專利：**
    ```powershell
    python -m GooglePatentsPdfDownloader US4405829A1
    ```
*   **一次下載多個專利：**
    （專利號碼之間用空格隔開）
    ```powershell
    python -m GooglePatentsPdfDownloader US4405829A1 EP0551921B1
    ```
*   **從文字檔讀取列表下載：**
    （將專利號碼寫在 `.txt` 檔案裡，每行一個）
    ```powershell
    python -m GooglePatentsPdfDownloader docs/data/patents.txt
    ```
*   **指定輸出資料夾：**
    （預設會下載到 `./pdf` 目錄）
    ```powershell
    python -m GooglePatentsPdfDownloader US4405829A1 --output "./my_patents"
    ```

### 2. 在 Python 程式碼中使用
如果您想將此功能整合到自己的 Python 腳本中：

```python
from GooglePatentsPdfDownloader import PatentDownloader

# 初始化下載器
downloader = PatentDownloader()

# 下載單個專利
downloader.download(patent="US4405829A1")

# 下載多個專利並指定儲存位置
downloader.download(
    patent=["US4405829A1", "EP0551921B1"],
    output_path="./my_pdf_files"
)
```

### 3. 進階參數說明
*   `--driver`: 指定 Chrome Driver 的路徑。
*   `--brave`: 使用 Brave 瀏覽器而不是 Chrome。
*   `--time`: 每次請求之間的等待時間（秒）。
*   `--rm-kind`: 移除專利號碼末尾的種類代碼（如 "A1"），增加搜尋成功率。