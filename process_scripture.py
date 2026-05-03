import re
from get_liturgy import extract_section_text

# 提取读经、福音的标题和正文文本
def extract_reading(liturgy_content, keyword):
    '''
    liturgy_content: 用get_liturgy.get_liturgy()爬取的包含当日礼仪全文的Tag对象
    keyword: "福音"、"读经一"、"读经二"
    返回: 标题, 内容字符串, 均为str类型
    先调用extract_section_text函数提取读经或福音所在tag，再从中提取标题和内容
    '''
    try:
        section = extract_section_text(liturgy_content, keyword)
        # print('-'*50,"\n提取到了：\n", section)
        for count, line in enumerate(section):  # 如果找不到keyword, 则 section为None, enumerate(Nobe)会报错，从而进入except
            if "恭" in line: # 用"恭"來檢索，而不是用引索，主要是为了在有长式和短式的的情况下也能正常工作
                title = line.replace(':', ' : ') # 在冒号前后加空格，方便阅读
                title = title.replace(',', ', ')  # 在逗号后加空格，方便阅读
                title = title.replace(',  ',', ') # 防止原文中逗号后本来就有空格时，上一句加了多余的空格
                content = section[count+1:]
                content[-1] = content[-1][0:-8] # 去掉末尾的“-上主的圣言”或“-基督的福音”
                content = "\u3000"*2 +"\n\u3000\u3000".join(content) # 在每段前加两个全角空格，并用换行符连接每段

                # 有长短两式时，万有真原会在长式中把短式没有的部分用【】括起来,这里去掉【】
                content = content.replace('【', '')
                content = content.replace('】', '')
                return title, content

    except:
        print(f"找不到{keyword}")
        return ['', ''] # 为了能格式化到applescript脚本里，让其正常运行




#######################################################################
## 切分extract_readings函数返回的content字符串
## 读经、福音正文标准格式： 115号粗体 繁体-楷，一页6行，每行16个汉字的宽度。
## 间距为0.9倍行距，字符间距 0%


#### split_reading要改的地方：20260315的福音，貌似是因为我的切割算法没考虑两个禁头词连续出现的情况（比如。」），导致出了问题
#### 20260322的福音又出问题了，原因尚未确认
#### 20260329圣枝主日又出问题，原因尚未确认
#### 20260503的两个读经都出问题，原因未确认

def split_reading(scripture):
    '''
    把读经或福音的正文切分为多个字符串，每个字符串刚好能填满一张slide
    scripture: 字符串，必须是用'\n'分段的一个字符串，不能是字符串列表
    返回：pages, 类型为列表，每个元素是一个字符串，表示一页slide的内容
    '''
    page_start, head , end, check_end = 0, 0, 0, 0
    char_num, line_num = 16, 6 # 每行的字数，每页的行数
    line_count = 0 # 当前已处理的行数

    # 行头尾禁则
    head_prohibit = ['，','。','!','？','：','；','、','）','」','』','》'] #暂且只放了中文标点
    end_prohibit = ['（','「','『','《']

    # 知识补充：python的切片操作，下引索越界不会报错，而是自动截断到序列末尾
    pages = []
    while head <= len(scripture)-1:
        check_end = head + char_num - 1

        if check_end >= len(scripture)-1:
            end = len(scripture) -1
            pages.append(scripture[page_start:end+1])
            break # 原则上还要检查一下head-len范围内是否有换行符，但我觉得最后16个汉字内出现换行符的可能性太小了，所以不检查了。

        if '\n' in scripture[head:check_end+2]:
            end = scripture.find('\n', head, check_end+2) # 在head到check_end+1范围内找第一个换行符，以其索引为end
            # 原则上，如果恰好换行符在check_end+1，而check_end处的字符是尾禁标点，则end应该为换行符前2位
            # 但是，对正常的汉语文本，不可能在段末出现end_prohibit中的标点
        elif (scripture[check_end] in end_prohibit) or (scripture[check_end +1] in head_prohibit):
            end = check_end - 1
        else:
            end = check_end
        
        head = end +1
        line_count += 1
        if line_count%line_num == 0:
            pages.append(scripture[page_start:end+1])
            page_start = end + 1

    # 换行符不可出现在页末，否则会在最下面多一个空行
    for i in range(len(pages)):
        if pages[i].endswith('\n'):
            pages[i] = pages[i][:-1]
    # 注意：下面这个写法不可行，因为 line 只是从 pages 列表里拿出来的一个临时变量（副本/引用），line = line[:-1] 并不会去修改 pages
    # for line in pages:
    #     if line[-1] == '\n':
    #         line = line[:-1]

    return pages



## 把上面两个函数合起来
def process_reading(Liturgy_content, keyword):
    '''
    Liturgy_content: 用get_liturgy.get_liturgy()爬取的包含当日礼仪全文的Tag对象
    keyword: "福音"、"读经一"、"读经二"
    返回: title, pages
    title: str类型，读经或福音的标题
    pages: list类型，每个元素是一个字符串，表示一页slide的内容
    '''
    title, content = extract_reading(Liturgy_content, keyword)
    pages = split_reading(content)
    return title, pages
