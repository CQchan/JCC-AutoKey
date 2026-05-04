# JCC-AutoSlides

JCC-AutoSlides 项目用于为东京耶稣会中国中心（Jesuit China Center, Tokyo）提供自动化的 Keynote 演示文稿生成支持。生成的演示文稿经进一步编辑、校对后，用于在每周的感恩圣祭中投影展示经文与歌曲内容。

## 安装依赖
```Shell
pip install -r requirement.txt
```

## Workflow
- 用`prompts.md`中的提示词，让LLM从图片中提取信友祷词和曲名列表
- 把 `make_slides.ipynb`中的`date`变量设为弥撒日期，把信友祷词相应地替换成LLM提取的
- 运行`make_slides.ipynb`，制作幻灯片
- 把`open_chants.py`中的曲名列表相应地替换成LLM提取的，运行`open_chants.py`打开所有歌曲的幻灯片
- 把歌曲幻灯片复制粘贴到弥撒幻灯片的相应位置
- 后续校对和修改


