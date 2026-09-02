import os
import subprocess # 用于调用系统命令打开文件
from pathlib import Path
from thefuzz import process, fuzz # 用于模糊匹配
from zhconv import convert  # 用于简繁转换

# --- 配置区域 ---
# iCloud 共享目录路径
# 提示：你可以把文件夹直接拖进终端里来获取这个路径
# 去掉表示终端语法中表示转义的反斜杠，因为python代码里不许要/来表示转义空格
SEARCH_DIR = Path("/Users/zbz/Library/Mobile Documents/com~apple~CloudDocs/彌撒用曲投影片")

# 本周歌单
# 本脚本用于自动从弥撒用曲投影片目录中打开歌单对应的Keynote或PowerPoint文件
CHANT_LIST = [
    "361 回歸父家 (第二段)",
    "457奉獻身心",
    "云上太阳",
    "208血染十架",
    "宝贵十架 (红3)",
    "让耶稣的爱围绕你 (红1)"
]


def find_and_open_songs(song_list, search_directory):
    # 1. 递归地获取目录下所有.key和.pptx文件
    # glob只能匹配单层目录，rglob可以递归检索子目录
    key_files = list(search_directory.rglob('*.key'))
    ppt_files = list(search_directory.rglob('*.pptx'))
    all_files = key_files + ppt_files

    
    file_names = [f.name for f in all_files]
    
    if not file_names:
        print(f"错误：在 {search_directory} 下没有找到任何 Keynote 或 PowerPoint 文件。")
        return

    print(f"--- 开始检索 {len(song_list)} 首歌曲 (简繁自动匹配) ---")

    for song in song_list:
        # 2. 准备搜索词变体 (简体 vs 繁体)
        # 即使输入是繁体，convert转zh-tw也不会报错，反之亦然，所以不需要预判输入类型
        term_simp = convert(song, 'zh-cn')
        term_trad = convert(song, 'zh-tw')

        # 3. 分别进行模糊匹配
        # extractOne 返回元组: (匹配到的文件名, 分数)
        # 使用 partial_ratio 以匹配包含关系 (如搜 "圣母颂" 匹配 "01_圣母颂_Final.key")
        match_s, score_s = process.extractOne(term_simp, file_names, scorer=fuzz.partial_ratio) or (None, 0)
        match_t, score_t = process.extractOne(term_trad, file_names, scorer=fuzz.partial_ratio) or (None, 0)

        # 4. 比较繁简两次匹配的结果，取分数更高者 (Winner Takes All)
        if score_s >= score_t:
            best_match_name = match_s
            best_score = score_s
            search_term_used = term_simp
            type_label = "简"
        else:
            best_match_name = match_t
            best_score = score_t
            search_term_used = term_trad
            type_label = "繁"

        # 5. 阈值判断与执行
        if best_score > 60:
            target_path = next((f for f in all_files if f.name == best_match_name), None)
            
            if target_path:
                # 打印日志显示是用什么变体匹配到的，方便确认
                print(f"✅ [{type_label} | {best_score}%] '{song}' (搜:'{search_term_used}') -> 打开: {best_match_name}")
                subprocess.run(["open", "-a", "Keynote", str(target_path)])
            else:
                print(f"❌ '{song}' 匹配到了 '{best_match_name}' 但路径解析失败。")
        else:
            print(f"⚠️ [匹配度过低] '{song}' 未找到对应文件 (简:{score_s}% / 繁:{score_t}%)，最接近的是: {best_match_name}")

if __name__ == "__main__":
    # 检查路径是否存在
    if not SEARCH_DIR.exists():
        print(f"路径不存在: {SEARCH_DIR}")
        print("请检查 iCloud 路径是否正确。")
    else:
        find_and_open_songs(CHANT_LIST, SEARCH_DIR)