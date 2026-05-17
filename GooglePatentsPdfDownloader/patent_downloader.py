from typing import List, Union, Optional
import os
import requests
import re
import time
import pandas as pd
from bs4 import BeautifulSoup


class PatentDownloader:
    
    base_url = "https://patents.google.com"
    uspto_url = "https://patentimages.storage.googleapis.com"
    
    def __init__(self):
        """
        初始化专利下载器
        """
        # 设置更现代、更全面的用户代理和请求头，模仿真实浏览器，以支持HTML解析功能
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36 Edg/115.0.1901.203',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9',
            'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
            'TE': 'trailers',
            'Cookie': 'PREF=ID=123456789abcdef; NID=123=abcdef123456789',
            'DNT': '1'
        }

    def download(self,
                 patent: Union[str, List[str]],
                 output_path: str = "./pdf",
                 waiting_time: int = 6,
                 remove_kind_codes: Optional[List[str]] = None) -> None:
        """Download patent document(s) as PDF

        Parameters
        ----------
        patent : str, list[str]
            Patent(s) to download.
            Ether a string containing a patent number (e.g., US4405829A1, EP0551921B1),
            or a list containing patent numbers,
            or a string containing the path and file name (CSV,TXT). The CSV needs a column named `patent_number`.
        output_path : str, optional
            An output path where documents are saved. Default is "./".
        waiting_time : int, optional
            Waiting time in seconds for each request. The default is 6.
        remove_kind_codes : list, optional
            A list containing the patent kind codes which should be removed from patent numbers. Default is None.

        Returns
        -------
        None.
        """
        if isinstance(patent, str) and os.path.isfile(patent):
            self.get_pdfs(
                patents=patent,
                output_path=output_path,
                waiting_time=waiting_time,
                remove_kind_codes=remove_kind_codes
            )
        elif isinstance(patent, list):
            self.get_pdfs(
                patents=patent,
                output_path=output_path,
                waiting_time=waiting_time,
                remove_kind_codes=remove_kind_codes
            )
        else:
            self.get_pdf(
                patent=patent,
                output_path=output_path,
                waiting_time=waiting_time,
                remove_kind_codes=remove_kind_codes
            )

    def get_pdf(self, patent: str, output_path: str = "./pdf", waiting_time: int = 6,
                remove_kind_codes: Optional[List[str]] = None) -> None:
        """
        下载单个专利文件
        """
        if remove_kind_codes:
            for remove_kind_code in remove_kind_codes:
                patent = re.sub(remove_kind_code + "$", "", patent)
        
        # 标准化专利号格式
        normalized_patent = self._normalize_patent_number(patent)
        print(f"正在下载专利: {normalized_patent}")
        
        # 确保输出目录存在
        path_prefix = os.path.abspath(output_path)
        validate_directory(path_prefix)
        
        # 尝试多种下载方法
        download_methods = [
            self._download_from_uspto,
            self._download_from_google_patents_direct,
            self._download_via_search
        ]
        
        success = False
        for method in download_methods:
            try:
                # 等待指定时间，避免请求过于频繁
                time.sleep(waiting_time)
                
                # 尝试当前下载方法
                success = method(normalized_patent, output_path, waiting_time)
                if success:
                    break
            except Exception as e:
                print(f"方法 {method.__name__} 失败: {str(e)}")
        
        if not success:
            print(f"所有下载方法均失败，无法下载专利 {normalized_patent}")
    
    def _download_from_uspto(self, patent: str, output_path: str, waiting_time: int) -> bool:
        """
        从USPTO直接下载专利PDF
        """
        print(f"尝试从USPTO下载: {patent}")
        
        # 解析专利号
        match = re.match(r'([A-Za-z]+)(\d+)([A-Za-z0-9]*)', patent)
        if not match:
            print("无法解析专利号格式")
            return False
        
        country = match.group(1).upper()
        number = match.group(2)
        kind = match.group(3)
        
        # 只处理美国专利
        if country != 'US':
            print("USPTO方法仅支持美国专利")
            return False
        
        # 尝试多种USPTO URL格式和其他可靠来源
        url_patterns = []
        
        # 对于美国专利，使用正确的数字分割方式
        padded_number = number.zfill(8)
        
        # USPTO图像库的正确URL格式
        # 格式1: 对于专利号，使用更准确的分割方式
        # 例如: US8223997B2 -> https://patentimages.storage.googleapis.com/08/223/997/B2/US08223997B2.pdf
        if len(padded_number) >= 7:
            part1 = padded_number[:2]  # 前2位
            part2 = padded_number[2:5]  # 接下来3位
            part3 = padded_number[5:]   # 剩余部分
            
            if kind:
                url_patterns.append(f"https://patentimages.storage.googleapis.com/{part1}/{part2}/{part3}/{kind}/US{padded_number}{kind}.pdf")
            else:
                url_patterns.append(f"https://patentimages.storage.googleapis.com/{part1}/{part2}/{part3}/US{padded_number}.pdf")
        
        # 其他可能的USPTO URL格式
        url_patterns.extend([
            # 格式2: 直接PDF链接
            f"https://patents.google.com/patent/US{number}/pdf",
            # 格式3: 带kind code的直接链接
            f"https://patents.google.com/patent/US{number}{kind}/pdf" if kind else "",
            # 格式4: 使用HTML参数的链接
            f"https://patents.google.com/patent/US{number}?print=false",
            # 格式5: USPTO公共PAIR系统格式
            f"https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/{number}",
            # 格式6: 简单的Google专利链接
            f"https://patents.google.com/patent/US{number}",
        ])
        
        # 移除空字符串
        url_patterns = [url for url in url_patterns if url]
        
        # 添加重试机制
        max_retries = 2
        
        for uspto_pdf_url in url_patterns:
            print(f"尝试URL格式: {uspto_pdf_url}")
            
            for retry in range(max_retries + 1):
                try:
                    # 发送请求
                    response = requests.get(uspto_pdf_url, headers=self.headers, stream=True, timeout=15)
                    
                    # 对于HTML页面，尝试从中提取PDF链接
                    if response.status_code == 200 and 'text/html' in response.headers.get('Content-Type', ''):
                        print(f"获取到HTML页面，尝试提取PDF链接")
                        soup = BeautifulSoup(response.text, 'html.parser')
                        
                        # 查找PDF下载链接
                        for link in soup.find_all('a', href=True):
                            href = link['href']
                            if 'pdf' in href.lower() or '.pdf' in href.lower():
                                # 构建完整URL
                                if href.startswith('http'):
                                    pdf_url = href
                                elif href.startswith('/'):
                                    pdf_url = f"https://patents.google.com{href}"
                                else:
                                    continue
                                
                                print(f"从HTML中提取PDF链接: {pdf_url}")
                                # 尝试下载提取的PDF链接
                                pdf_response = requests.get(pdf_url, headers=self.headers, stream=True, timeout=15)
                                if pdf_response.status_code == 200 and (pdf_response.headers.get('Content-Type') == 'application/pdf' or pdf_response.content.startswith(b'%PDF-')):
                                    # 保存文件
                                    pdf_file_path = os.path.join(os.path.abspath(output_path), f'{patent}.pdf')
                                    with open(pdf_file_path, 'wb') as pdf_file:
                                        for chunk in pdf_response.iter_content(chunk_size=8192):
                                            if chunk:
                                                pdf_file.write(chunk)
                                    print(f'>>> 从提取的链接成功下载专利 {patent} <<<')
                                    print(f'文件保存路径: {pdf_file_path}')
                                    return True
                    # 直接是PDF文件
                    elif response.status_code == 200 and (response.headers.get('Content-Type') == 'application/pdf' or response.content.startswith(b'%PDF-')):
                        # 保存文件
                        pdf_file_path = os.path.join(os.path.abspath(output_path), f'{patent}.pdf')
                        with open(pdf_file_path, 'wb') as pdf_file:
                            for chunk in response.iter_content(chunk_size=8192):
                                if chunk:
                                    pdf_file.write(chunk)
                        print(f'>>> 直接下载成功专利 {patent} <<<')
                        print(f'文件保存路径: {pdf_file_path}')
                        return True
                    
                    break  # 如果请求成功但不是PDF，继续尝试下一个URL
                    
                except Exception as e:
                    if retry < max_retries:
                        print(f"URL {uspto_pdf_url} 尝试 {retry+1} 失败: {str(e)}，将重试...")
                        time.sleep(2)  # 等待后重试
                    else:
                        print(f"URL {uspto_pdf_url} 所有重试均失败: {str(e)}")
        
        return False
    
    def _download_from_google_patents_direct(self, patent: str, output_path: str, waiting_time: int) -> bool:
        """
        从Google Patents直接下载PDF
        """
        print(f"尝试从Google Patents直接下载: {patent}")
        
        # 构建直接PDF下载链接
        pdf_url = self._build_direct_pdf_url(patent)
        
        # 发送请求
        response = requests.get(pdf_url, headers=self.headers, stream=True, timeout=10)
        if response.status_code != 200:
            print(f"直接下载失败，状态码: {response.status_code}")
            return False
        
        # 检查是否为PDF格式
        content_type = response.headers.get('Content-Type', '')
        is_pdf = content_type == 'application/pdf' or response.content.startswith(b'%PDF-')
        
        if is_pdf:
            # 保存PDF文件
            pdf_file_path = os.path.join(os.path.abspath(output_path), f'{patent}.pdf')
            with open(pdf_file_path, 'wb') as pdf_file:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        pdf_file.write(chunk)
            
            print(f'>>> 从Google Patents直接下载成功 <<<')
            print(f'文件保存路径: {pdf_file_path}')
            return True
        else:
            print(f"下载的内容不是PDF格式 (Content-Type: {content_type})")
            return False

    def _normalize_patent_number(self, patent: str) -> str:
        """
        标准化专利号格式
        """
        # 移除空格和连字符
        patent = re.sub(r'[-\s]', '', patent)
        return patent
    
    def _build_direct_pdf_url(self, patent: str) -> str:
        """
        直接构建PDF下载链接
        """
        # 提取国家代码和数字部分
        match = re.match(r'([A-Za-z]+)(\d+)([A-Za-z0-9]*)', patent)
        if match:
            country = match.group(1).upper()
            number = match.group(2)
            kind = match.group(3)
            # 使用更新的Google Patents URL格式
            return f"{self.base_url}/patent/{country}{number}/{kind}/pdf"
        else:
            # 如果无法解析，使用专利号作为参数
            return f"{self.base_url}/patent/{patent}/pdf"
    
    def _download_via_search(self, patent: str, output_path: str, waiting_time: int) -> None:
        """
        通过搜索页面获取PDF链接
        """
        # 使用更新的搜索URL格式
        search_url = f"{self.base_url}/?q={patent}"
        print(f"尝试通过搜索页面获取: {search_url}")
        
        # 发送搜索请求，添加cookies支持
        session = requests.Session()
        session.headers.update(self.headers)
        response = session.get(search_url)
        response.raise_for_status()
        
        # 解析HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 查找PDF链接
        pdf_link = None
        
        # 方法1: 查找专利详情页面链接
        patent_link = None
        for link in soup.find_all('a', href=True):
            href = link['href']
            # 查找专利详情页面链接
            if href.startswith('/patent/'):
                # 检查是否包含专利号的主要部分（数字部分）
                patent_number_part = re.search(r'(\d+)', patent)
                if patent_number_part and patent_number_part.group(1) in href:
                    patent_link = href
                    # 从详情页面链接构建PDF链接
                    pdf_link = f"{self.base_url}{href}/pdf"
                    break
        
        # 方法2: 尝试不同的URL格式构建
        if not pdf_link:
            # 尝试多种可能的URL格式
            url_formats = [
                f"{self.base_url}/patent/{patent}/pdf",
                f"{self.base_url}/patent/{patent.replace('B2', '')}/pdf",
                f"{self.base_url}/patent/{patent.replace('B1', '')}/pdf",
            ]
            
            # 尝试每种格式，直到找到有效的链接
            for test_url in url_formats:
                try:
                    print(f"尝试备用URL格式: {test_url}")
                    test_response = session.get(test_url, timeout=5)
                    if test_response.status_code == 200 and (
                        test_response.headers.get('Content-Type') == 'application/pdf' or 
                        test_response.content.startswith(b'%PDF-')
                    ):
                        pdf_link = test_url
                        break
                except Exception:
                    continue
        
        # 如果找到PDF链接，下载文件
        if pdf_link:
            print(f"找到PDF链接: {pdf_link}")
            
            # 下载PDF文件
            time.sleep(waiting_time)
            response = session.get(pdf_link, stream=True)
            response.raise_for_status()
            
            # 检查是否为有效的PDF
            content_type = response.headers.get('Content-Type', '')
            is_pdf = content_type == 'application/pdf' or response.content.startswith(b'%PDF-')
            
            if is_pdf:
                # 保存文件
                path_prefix = os.path.abspath(output_path)
                pdf_file_path = os.path.join(path_prefix, f'{patent}.pdf')
                with open(pdf_file_path, 'wb') as pdf_file:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            pdf_file.write(chunk)
                
                print(f'>>> 通过搜索页面成功下载专利 {patent} <<<')
                print(f'文件保存路径: {pdf_file_path}')
            else:
                # 尝试另一种方法：通过专利详情页面提取PDF链接
                try:
                    print(f"尝试从专利详情页面提取PDF链接")
                    detail_url = f"{self.base_url}{patent_link}" if patent_link else f"{self.base_url}/patent/{patent}"
                    detail_response = session.get(detail_url)
                    detail_soup = BeautifulSoup(detail_response.text, 'html.parser')
                    
                    # 查找包含PDF链接的meta标签或其他元素
                    meta_pdf = detail_soup.find('meta', {'name': 'description'})
                    if meta_pdf and 'pdf' in meta_pdf.get('content', '').lower():
                        # 尝试构建PDF URL
                        pdf_url = f"{detail_url}/pdf"
                        pdf_response = session.get(pdf_url, stream=True)
                        if pdf_response.status_code == 200 and pdf_response.content.startswith(b'%PDF-'):
                            path_prefix = os.path.abspath(output_path)
                            pdf_file_path = os.path.join(path_prefix, f'{patent}.pdf')
                            with open(pdf_file_path, 'wb') as pdf_file:
                                for chunk in pdf_response.iter_content(chunk_size=8192):
                                    if chunk:
                                        pdf_file.write(chunk)
                            print(f'>>> 从详情页面成功下载专利 {patent} <<<')
                            print(f'文件保存路径: {pdf_file_path}')
                            return
                except Exception as e:
                    print(f"从详情页面提取PDF链接失败: {str(e)}")
                
                raise ValueError(f"下载的内容不是有效的PDF格式 (Content-Type: {content_type})")
        else:
            # 最后尝试直接访问专利详情页面并保存HTML中的PDF
            final_attempt_url = f"{self.base_url}/patent/{patent}"
            print(f"尝试最后方法: 直接访问专利详情页面 {final_attempt_url}")
            
            try:
                final_response = session.get(final_attempt_url)
                if final_response.status_code == 200:
                    # 解析页面查找任何PDF相关链接
                    final_soup = BeautifulSoup(final_response.text, 'html.parser')
                    
                    # 查找可能的PDF下载链接
                    for script in final_soup.find_all('script'):
                        script_content = script.string or ''
                        if 'pdf' in script_content.lower() and 'url' in script_content.lower():
                            # 尝试从JavaScript中提取PDF URL
                            url_match = re.search(r'(https?://[^"\'\s]+\.pdf|[^"\'\s]+/pdf)', script_content)
                            if url_match:
                                potential_pdf_url = url_match.group(1)
                                if not potential_pdf_url.startswith(('http://', 'https://')):
                                    if potential_pdf_url.startswith('/'):
                                        potential_pdf_url = f"{self.base_url}{potential_pdf_url}"
                                    else:
                                        potential_pdf_url = f"{self.base_url}/{potential_pdf_url}"
                                
                                print(f"从JavaScript中找到潜在PDF链接: {potential_pdf_url}")
                                pdf_response = session.get(potential_pdf_url, stream=True)
                                if pdf_response.status_code == 200 and pdf_response.content.startswith(b'%PDF-'):
                                    path_prefix = os.path.abspath(output_path)
                                    pdf_file_path = os.path.join(path_prefix, f'{patent}.pdf')
                                    with open(pdf_file_path, 'wb') as pdf_file:
                                        for chunk in pdf_response.iter_content(chunk_size=8192):
                                            if chunk:
                                                pdf_file.write(chunk)
                                    print(f'>>> 从JavaScript中成功下载专利 {patent} <<<')
                                    print(f'文件保存路径: {pdf_file_path}')
                                    return
            except Exception as e:
                print(f"最后尝试失败: {str(e)}")
                
            raise FileNotFoundError(f"无法找到专利 {patent} 的PDF链接")

    def get_pdfs(self, patents: Union[List[str], str], output_path: str = "./pdf", waiting_time: int = 6,
                 remove_kind_codes: Optional[List[str]] = None) -> None:
        """
        批量下载专利文件
        """
        if isinstance(patents, str):
            if patents.lower().endswith('csv'):
                df_patents = pd.read_csv(patents)
                patents = df_patents['patent_number'].to_list()
            elif patents.lower().endswith('txt'):
                with open(patents, 'r') as txt_file:
                    patents = txt_file.read().splitlines()
            else:
                raise NotImplementedError(f'不支持的文件类型: {patents}')

        # 去重和过滤空值
        patents = [p for p in patents if p and p.strip()]  # 过滤空值
        patents = list(set(patents))  # 去重
        
        print(f"开始下载 {len(patents)} 个专利文件")
        
        for i, patent in enumerate(patents):
            print(f"剩余 {len(patents) - i} 个专利需要下载")
            self.get_pdf(
                patent=patent,
                output_path=output_path,
                waiting_time=waiting_time,
                remove_kind_codes=remove_kind_codes
            )
        
        print("所有专利下载任务完成")


def validate_directory(directory: str) -> None:
    """
    确保目录存在，如果不存在则创建
    """
    if not os.path.isdir(directory):
        os.makedirs(directory, exist_ok=True)  # 使用exist_ok避免竞争条件