"""
get_liturgy.py: 从万有真原网站获取指定日期的弥撒经文并打印

使用示例：
    # 显示帮助信息
    python -W ignore get_liturgy.py -h

    # 获取2024年1月1日的经文
    python get_liturgy.py 2024-01-01

    # 获取2024年1月1日的经文（原文为简体），并转换为香港繁体
    python get_liturgy.py 2024-01-01 -z zh-hk    
"""

import argparse
import re
from datetime import datetime #datetime模块：提供用于操作日期和时间的类

import requests
from bs4 import BeautifulSoup
from zhconv import convert


def get_args():
    class CustomFormatter(argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter):
        pass

    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=CustomFormatter
        # formatter_class=argparse.ArgumentDefaultsHelpFormatter # 自动在帮助中显示默认值
    )

    # 1. 必选参数：日期
    parser.add_argument(
        "date",
        type=valid_date,
        help="查询日期 (格式: YYYY-MM-DD)"
    )

    # 2. 可选参数：语言转换
    parser.add_argument(
        "-z", "--zh_convert", # 增加短选项 -z 方便输入
        default="none",
        choices=["none", "zh-cn", "zh-tw", "zh-hk", "zh-sg", "zh-hans", "zh-hant"],
        help="中文转换选项"
    )
    ### 被解析后的命令行参数被封装在一个argparse.
    ### Namespace对象其实就是一个简化版字典，直接通过点号访问属性，例如 args.date, args.zh_convert
    return parser.parse_args()
### 知识补充：add_argument() 方法用于定义该脚本可以接受的命令行参数。
### "date"无前缀，表示这是个位置参数（必须且顺序固定），参数名就是"date"
### "-c", "--zh_convert" 带有前缀，表示这是个可选参数，可以用短选项 -c 或长选项 --zh_convert 来指定该参数，参数名为 zh_convert
### parser.parse_args() 会提取命令行参数，并封装进一个Namespace对象并返回。参数名为属性名(Attribute Name)。
### 通过指定 type=valid_date，date 参数会被传递给valid_date函数执行。
### 如果valid_date成功返回 datetime.date 对象，则该对象会赋值给 Namespace对象的date属性的属性值(Attribute Value)。



def valid_date(date_str):
    """
    校验日期字符串(date_str)是否符合 YYYY-MM-DD 格式

    :param date_str: 日期字符串
    :return: date_str对应的datetime.date 对象
    """
    # 检查输入的date_str与正则表达式r"^\d{4}-\d{2}-\d{2}$"是否匹配
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
        raise argparse.ArgumentTypeError(
            f"日期格式错误: '{date_str}'。请严格使用 YYYY-MM-DD 格式（例如：2024-01-01，不可简写为 2024-1-1）。"
        )
    
    # 检查日期数值是否合法（如月份不大于12，日期在该月范围内）
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(f"无效的日期数值: '{date_str}'。")



def get_liturgy(date):
    """
    根据日期获取当日弥撒经文的 HTML 容器对象。
    :param date: datetime.date 对象
    :return: BeautifulSoup 的 Tag 对象 (div class="article-content") 或 None 
    """
    url = f"https://www.wanyouzhenyuan.cn/index.php?m=daily&stype=mass&date={date}"
    # type of date: <class 'datetime.date'>, 但是f-string 会自动调用 args.date.__str__()，结果就是标准的 YYYY-MM-DD 格式字符串
    # print(f"type of date: {type(date)}")
    # 从而，get_liturgy的兼容性变得很好，既可以传字符串，又可以传 datetime.date 对象，比较方便在别的脚本中调用。
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        response.encoding = 'utf-8'

        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 定位核心内容区域
        content_div = soup.find('div', class_='article-content')
        
        if content_div:
            return content_div
        else:
            print(f"[{date}] 错误：页面中未找到 class='article-content' 的容器。")
            return None

    except Exception as e:
        print(f"[{date}] 网络请求或解析出错: {e}")
        return None


def extract_section_text(content, keyword, zh_convert='none'):
    '''
    keyword: eg. "title", "集祷经", "读经一", "阿肋路亚", "福音", "献礼经", etc.
    zh_convert: none 不做转换 zh-cn 大陆简体  zh-tw 台灣正體  zh-hk 香港繁體  zh-sg 马新简体  zh-hans 简体  zh-hant 繁體
    '''
    if keyword == "title":
        title = content.h3.get_text(strip=True) # 获取h3 tag内的标题，就是"常年期第四主日"这种
        if zh_convert != 'none': title = convert(title, zh_convert)
        return [title]
    
    else:
        # 为不同关键词定义不同的匹配规则
        # lambda定义了一个匿名函数, 其函数名 function.__name__ = '<lambda>'
        matching_rules = {
            "福音": lambda text: ("福音" in text) and ("前欢呼" not in text), # 避免想匹配"福音"时误匹配到"福音前欢呼"
            "福音前欢呼": lambda text: "福音前欢呼" in text,
            # 默认规则：包含关键词即可
            "default": lambda text: keyword in text
        }
        # 获取匹配规则
        # dictionary.get(keyname, value): 若keyname不在字典中，就返回value. 可选，默认为None.
        match_func = matching_rules.get(keyword, matching_rules["default"]) 

        for strong in content.find_all('strong'):
            text = strong.get_text(strip=False)
            
            # 使用对应的匹配规则
            if match_func(text):
                p = strong.find_parent('p')
                if p:
                    lines = list(p.stripped_strings)
                    if zh_convert != 'none': lines = [convert(line, zh_convert) for line in lines]
                    return lines
                    # 我算是看懂了，因为这里直接return了，所以如果有多个匹配项，只会返回第一个。这个需要日后修改。

        print(keyword + " 内容获取失败")
        return None
### 知识补充: title是一个字符串，[title] 的方括号是为了把字符串转换成列表。
### 當你對一個東西進行 for...in 時，Python 會問這個對象：「你的最小組成單位是什麼？」
### 字符串的最小組成單位是「字符」，所以 for line in "圣周三" 會依次得到 '圣', '周', '三'，这样打印出来一个字就占了一行。
### 而列表的最小組成單位是「元素」，所以 for line in ["圣周三"] 就得到 "圣周三" 這個整體元素。


################################################################################
##################################下面为主流程####################################
################################################################################

if __name__ == "__main__":
    # 该if语句的含义：当此脚本被直接运行时执行下方代码块，被导入为模块时则不执行。
    ### 知识补充：运行或import一个.py文件时，Python 解释器会在内存中创建一个对应的 模块对象 (Module Object)
    ### __name__是模块对象的属性，很多对象都有这个属性，如函数、方法、类等
    ### 如果直接把改代码作为脚本运行, Python 解释器会将__name__ 赋值为 "__main__"
    ### 如果该脚本被作为模块import，__name__ 则被赋值为模块名

    args = get_args()
    ### args.date 是一个 datetime.date 对象，可以直接用于日期相关操作。后面的代码中需要将其转换为字符串格式 "YYYY-MM-DD" 来构造 URL。

    
    # 此时 args.date 已经是 datetime.date 对象，可以直接使用
    print('\n')
    print(f"目标日期：{args.date}")
    print(f"转换模式：{args.zh_convert}")
    
    ### 于是，这一块下面的代码（获取参数、打印日期等）就会被执行。
    


    liturgy_list = ["title", "集祷经", "读经一", "答唱咏", "阿肋路亚", "福音前欢呼", "读经二", "福音", "短式", "献礼经", "领圣体后经"]
    # 没考虑有多个"短式"tag的情况，这里只会取第一个
    # "阿肋路亚"就是福音前欢呼，从圣灰礼仪到复活节前夕，礼仪中完全禁用“阿肋路亚”
    liturgy_content = get_liturgy(args.date)

    print('\n')
    for item in liturgy_list:
        print(f"--- {item} ---")
        text= extract_section_text(liturgy_content, item, zh_convert=args.zh_convert)
        if text:
            for line in text:
                line = convert(line, args.zh_convert)
                print(line, "\n")
                # print(line, end="\n")
        print("\n")

    url = f"https://www.wanyouzhenyuan.cn/index.php?m=daily&stype=mass&date={args.date}"
    print(f"经文来源：{url}",'\n')