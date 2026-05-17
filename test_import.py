# 测试导入 GooglePatentsPdfDownloader 模块

try:
    # 尝试正确的导入方式
    from GooglePatentsPdfDownloader import PatentDownloader
    print("成功导入 PatentDownloader!")
    
    # 创建实例验证功能
    downloader = PatentDownloader()
    print("成功创建 PatentDownloader 实例!")
    print("模块路径问题已解决")
    
except ImportError as e:
    print(f"导入错误: {e}")
    print("请检查模块安装和路径配置")