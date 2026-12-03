# -*- coding: utf-8 -*-
"""散热调研 CEO 汇报 · slide 生成器

关键：样式块必须用字面量字符串（花括号双写 {{ }}），
不能用 f-string（f-string 会把 {{ 折叠成 { ，导致 DSL 解析失败）。
动态内容用 @@占位符@@ + .replace() 注入。
"""
import io, os, json

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'slides')
os.makedirs(OUT, exist_ok=True)

C = {
    'main': '#193B5B', 'sub': '#7896B2', 'gold': '#B07D1F', 'ink': '#242D36',
    'muted': '#5B6B7B', 'line': '#E7ECF0', 'red': '#8A1E1E', 'green': '#2F6B4F',
    'faint': '#8A97A5', 'soft': '#FAFBFC',
}

T_HEADER = """    <Box style={{ flexDirection: 'column', gap: '12px' }}>
        <Box style={{ flexDirection: 'row', alignItems: 'center', gap: '12px' }}>
            <Box style={{ width: '30px', height: '30px', background: '@@MAIN@@', borderRadius: '3px', justifyContent: 'center', alignItems: 'center' }}>
                <Text style={{ fontSize: '15px', fontWeight: 'bold', color: '#FFFFFF' }}>@@NUM@@</Text>
            </Box>
            <Text style={{ fontSize: '30px', fontWeight: 'bold', color: '@@MAIN@@', lineHeight: '1.25', flex: '1' }}>
                @@TITLE@@
            </Text>
        </Box>
        <Box style={{ height: '1px', background: '@@LINE@@', width: '100%' }} />
    </Box>"""

T_FOOTER = """    <Box style={{ position: 'absolute', left: '60px', right: '60px', bottom: '26px', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <Text style={{ fontSize: '13px', color: '@@FAINT@@' }}>@@SRC@@</Text>
        <Text style={{ fontSize: '13px', color: '@@FAINT@@' }}>@@PG@@ / 29</Text>
    </Box>"""

T_PAGE = """<Slide style={{
    width: '1280px',
    height: '720px',
    padding: '56px 60px',
    background: '#FFFFFF',
    flexDirection: 'column',
    gap: '20px',
}}>
@@HEADER@@
@@BODY@@
@@FOOTER@@
</Slide>
"""

T_SECTION = """<Slide style={{
    width: '1280px',
    height: '720px',
    padding: '56px 60px',
    background: '#FFFFFF',
    flexDirection: 'column',
    justifyContent: 'space-between',
}}>
    <Box style={{ flexDirection: 'column', gap: '10px' }}>
        <Box style={{ flexDirection: 'row', alignItems: 'center', gap: '14px' }}>
            <Box style={{ width: '44px', height: '6px', background: '@@GOLD@@' }} />
            <Text style={{ fontSize: '16px', color: '@@SUB@@', letterSpacing: '3px' }}>@@NUM@@</Text>
        </Box>
        <Text style={{ fontSize: '54px', fontWeight: 'bold', color: '@@MAIN@@', lineHeight: '1.2' }}>
            @@TITLE@@
        </Text>
        <Text style={{ fontSize: '20px', color: '@@MUTED@@', lineHeight: '1.5', marginTop: '4px' }}>
            @@SUB2@@
        </Text>
    </Box>

    <Box style={{ flexDirection: 'column', gap: '20px', padding: '32px 36px', background: '@@MAIN@@', borderRadius: '8px' }}>
@@BULLETS@@    </Box>
@@FOOTER@@
</Slide>
"""

T_TABLE = """            <Table
                style={{ width: '100%', height: '@@H@@px' }}
                defaultTextStyle={{ fontSize: '@@FS@@px', textAlign: 'left', color: '@@INK@@' }}
                defaultCellStyle={{
                    border: {
                        left: { width: 1, color: '@@LINE@@' },
                        right: { width: 1, color: '@@LINE@@' },
                        top: { width: 1, color: '@@LINE@@' },
                        bottom: { width: 1, color: '@@LINE@@' },
                    },
                    padding: '8px 12px',
                    verticalAlign: 'middle',
                }}
                columnWidths={@@COLS@@}
                cells={@@CELLS@@}
            />"""

T_CARD = """            <Box style={{ flexDirection: 'column', gap: '9px', padding: '16px', background: '@@BG@@', border: '@@BORDER@@', borderRadius: '6px' }}>
                <Text style={{ fontSize: '@@TFS@@px', fontWeight: 'bold', color: '@@TCOLOR@@', lineHeight: '1.4' }}>
                    @@TITLE@@
                </Text>
@@BODY@@
            </Box>"""

T_TEXT = """                <Text style={{ fontSize: '@@FS@@px', color: '@@COLOR@@', fontWeight: '@@BOLD@@', lineHeight: '@@LH@@' }}>
                    @@TEXT@@
                </Text>"""

T_UL_ITEM = """                <Box style={{ flexDirection: 'row', gap: '9px', alignItems: 'flex-start' }}>
                    <Box style={{ width: '5px', height: '5px', background: '@@SUB@@', marginTop: '8px', borderRadius: '3px' }} />
                    <Text style={{ fontSize: '@@FS@@px', color: '@@COLOR@@', lineHeight: '1.5', flex: '1' }}>@@TEXT@@</Text>
                </Box>"""

T_UL = """            <Box style={{ flexDirection: 'column', gap: '@@GAP@@' }}>
@@ITEMS@@            </Box>"""


def fill(template, mapping):
    out = template
    for k, v in mapping.items():
        out = out.replace('@@' + k + '@@', str(v))
    return out


def col(v):
    return v.replace('"', "'")


def header(num, title):
    return fill(T_HEADER, {'MAIN': C['main'], 'NUM': num, 'TITLE': title, 'LINE': C['line']})


def footer(src, pg):
    return fill(T_FOOTER, {'FAINT': C['faint'], 'SRC': col(src), 'PG': pg})


def page(body, num, title, src, pg):
    return fill(T_PAGE, {'HEADER': header(num, title), 'BODY': body, 'FOOTER': footer(src, pg)})


def section(num, title, sub, bullets, pg, src):
    b = ""
    for t_, d in bullets:
        b += fill("""            <Box style={{ flexDirection: 'row', gap: '12px', alignItems: 'flex-start' }}>
                <Box style={{ width: '6px', height: '6px', background: '@@GOLD@@', marginTop: '9px', borderRadius: '3px' }} />
                <Text style={{ fontSize: '19px', color: '#FFFFFF', lineHeight: '1.5', flex: '1' }}>
                    @@T@@　<span style={{ color: '#9FB6CA', fontSize: '16px' }}>@@D@@</span>
                </Text>
            </Box>
""", {'GOLD': C['gold'], 'T': t_, 'D': d})
    return fill(T_SECTION, {
        'NUM': num, 'TITLE': title, 'SUB2': sub, 'MAIN': C['main'], 'SUB': C['sub'],
        'MUTED': C['muted'], 'GOLD': C['gold'], 'BULLETS': b, 'FOOTER': footer(src, pg)})


def tbl(headers, rows, widths=None, h=250, fs=15):
    widths = widths or [1] * len(headers)

    def mk(txt, hdr=False, bold=False, color=None, bg=None):
        st = {}
        if hdr or bold:
            st["bold"] = True
        if color:
            st["color"] = color
        cs = {}
        if bg:
            cs["background"] = {"color": bg}
        return {"text": str(txt), "textStyle": st, "cellStyle": cs}

    def norm(v):
        if isinstance(v, (list, tuple)):
            txt = v[0]
            bold = v[1] if len(v) > 1 and isinstance(v[1], bool) else False
            cc = v[2] if len(v) > 2 and isinstance(v[2], str) else None
            return txt, bold, cc
        return v, False, None

    cells = [[mk(x, hdr=True, color='#FFFFFF', bg=C['main']) for x in headers]]
    for r in rows:
        cells.append([mk(*norm(v)) for v in r])
    cells_json = json.dumps(cells, ensure_ascii=False)
    cols = "[" + ", ".join(str(w) for w in widths) + "]" 
    return fill(T_TABLE, {'H': h, 'FS': fs, 'INK': C['ink'], 'LINE': C['line'],
                          'COLS': cols, 'CELLS': cells_json})


def card(title, body, accent=None, bg=None, border='1px solid #D5D9DF', tfs=16, tcolor=None):
    accent = accent or C['main']
    tcolor = tcolor or accent
    return fill(T_CARD, {'TITLE': title, 'BODY': body, 'BG': bg if bg else '#FFFFFF',
                         'BORDER': border, 'TCOLOR': tcolor, 'TFS': tfs})


def t(text, fs=15, color=None, bold=False, lh=1.5):
    return fill(T_TEXT, {'FS': fs, 'COLOR': color or C['ink'],
                         'BOLD': 'bold' if bold else 'normal', 'LH': lh, 'TEXT': text})


def ul(items, fs=15, color=None, gap='7px'):
    color = color or C['muted']
    s = ""
    for it in items:
        s += fill(T_UL_ITEM, {'SUB': C['sub'], 'FS': fs, 'COLOR': color, 'TEXT': it})
    return fill(T_UL, {'GAP': gap, 'ITEMS': s})


P = {}

P[2] = page("""    <Box style={{ flexDirection: 'row', gap: '28px', flex: '1' }}>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '16px' }}>
            <Box style={{ flexDirection: 'row', gap: '14px', alignItems: 'baseline' }}>
                <Text style={{ fontSize: '17px', fontWeight: 'bold', color: '@@GOLD@@' }}>01</Text>
                <Text style={{ fontSize: '19px', color: '@@INK@@' }}>我推翻了我们自己的三条</Text>
            </Box>
            <Box style={{ flexDirection: 'row', gap: '14px', alignItems: 'baseline' }}>
                <Text style={{ fontSize: '17px', fontWeight: 'bold', color: '@@GOLD@@' }}>02</Text>
                <Text style={{ fontSize: '19px', color: '@@INK@@' }}>真正的问题是什么</Text>
            </Box>
            <Box style={{ flexDirection: 'row', gap: '14px', alignItems: 'baseline' }}>
                <Text style={{ fontSize: '17px', fontWeight: 'bold', color: '@@GOLD@@' }}>03</Text>
                <Text style={{ fontSize: '19px', color: '@@INK@@' }}>市场与钱在哪</Text>
            </Box>
            <Box style={{ flexDirection: 'row', gap: '14px', alignItems: 'baseline' }}>
                <Text style={{ fontSize: '17px', fontWeight: 'bold', color: '@@GOLD@@' }}>04</Text>
                <Text style={{ fontSize: '19px', color: '@@INK@@' }}>我们进不去的那道门</Text>
            </Box>
            <Box style={{ flexDirection: 'row', gap: '14px', alignItems: 'baseline' }}>
                <Text style={{ fontSize: '17px', fontWeight: 'bold', color: '@@GOLD@@' }}>05</Text>
                <Text style={{ fontSize: '19px', color: '@@INK@@' }}>我们的产品定义错在哪</Text>
            </Box>
        </Box>
        <Box style={{ width: '1px', background: '@@LINE@@' }} />
        <Box style={{ flex: '1', flexDirection: 'column', gap: '16px' }}>
            <Box style={{ flexDirection: 'row', gap: '14px', alignItems: 'baseline' }}>
                <Text style={{ fontSize: '17px', fontWeight: 'bold', color: '@@GOLD@@' }}>06</Text>
                <Text style={{ fontSize: '19px', color: '@@INK@@' }}>五件我还不知道的事</Text>
            </Box>
            <Box style={{ flexDirection: 'row', gap: '14px', alignItems: 'baseline' }}>
                <Text style={{ fontSize: '17px', fontWeight: 'bold', color: '@@GOLD@@' }}>07</Text>
                <Text style={{ fontSize: '19px', color: '@@INK@@' }}>请您拍三件事</Text>
            </Box>
            <Box style={{ marginTop: '18px', padding: '18px', background: '@@SOFT@@', border: '1px dashed #C3CDD6', borderRadius: '6px', flexDirection: 'column', gap: '9px' }}>
@@BODY@@
            </Box>
        </Box>
    </Box>
""", "", "目录", "汇报结构：7 段 · 35 分钟", 2).replace('@@BODY@@', "".join([
    t('全场 29 页 · 35 分钟', 15, C['ink'], True),
    t('每页标题都是一个判断句，不是标签。', 15, C['muted']),
    t('所有数字带等级标注：🅐 可复核 / 🟡 需带限定。', 15, C['muted']),
    t('本页不放数字是刻意的 —— 开场就抛数字会让人只记住数字。', 15, C['muted']),
])).replace('@@GOLD@@', C['gold']).replace('@@INK@@', C['ink']).replace('@@LINE@@', C['line']).replace('@@SOFT@@', C['soft'])

P[3] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.15', flexDirection: 'column', gap: '12px' }}>
@@LEFT@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@RIGHT@@
        </Box>
    </Box>
""", "", "一页看懂：三个推翻、五个事实、三个决定", "口径源：03-散热调研结论层", 3).replace('@@LEFT@@', "".join([
    card('我推翻了我们自己的三条', ul([
        "<b style='color:#8A1E1E'>「结构件级存在工具真空」</b> — 错。奇瑞、TCL、河南科大已买永久许可",
        "<b style='color:#8A1E1E'>「3.64 亿是我们的市场」</b> — 错。它是靶子，不是目标",
        "<b style='color:#8A1E1E'>「客户普遍未用 AI」</b> — 错。AI 已嵌进别人家的工具",
    ], 15), accent=C['red']),
    card('但真正的问题被找出来了', ul([
        '客户缺的是<b style="color:#193B5B">台架</b>，不是软件 — 一半散热公司没有热测试环境',
        '真竞品是<b style="color:#193B5B">「什么都不做」</b> — 价格为零，我们打错了战场',
        '雇主买的是<b style="color:#193B5B">闭环</b>，不是一个软件',
    ], 15), accent=C['main']),
    card('我们的位置', t('算完<b style="color:#B07D1F">敢签字</b> — 这块地专业 CAE 与云厂商之间没人系统占', 16), accent=C['gold']),
])).replace('@@RIGHT@@', "".join([
    card('请您拍三件事', ul([
        '<b>D1</b> 做，但只做「结构件 + 材料替代」',
        '<b>D2</b> 付费设计评估服务 → 软件许可 → 硬件盒（不主动推）',
        '<b>D3</b> 押一个三方盲测，客户历史项目、混合编号、≥5 名工程师盲分辨',
    ], 15), accent=C['gold'], bg=C['main'], tcolor='#FFFFFF'),
    card('三条止损线（我先写死，避免自欺）', ul([
        '拿不到 3 家历史项目 → <b>模式不成立</b>',
        '12 家里不到 6 家有具体项目 → <b>重做细分</b>',
        '3 家都说没软件预算 → <b>卖软件判死</b>',
    ], 14), accent=C['red'], border='1px dashed #D8C0C0'),
    card('我需要的三样东西', ul([
        'IDC 报告原文（3.64 亿目前是二手转述）',
        '57 家里哪 6 家可以先打电话',
        '授权签一份历史项目盲测协议',
    ], 14), accent=C['sub']),
]))

P[4] = section("01", "我推翻了我们自己的三条",
    "这三条是我们前几版材料里写着的。每一条都是靠外部证据推翻的，不是靠讨论。",
    [("推翻①", "客户已在买永久许可，工具真空不存在"),
     ("推翻②", "3.64 亿是排除法的靶子，不是我们的市场"),
     ("推翻③", "AI 已嵌入既有工程链，我们在有玩家的赛道上竞争")],
    4, "一段：6 分钟")

P[5] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.45', flexDirection: 'column', gap: '11px' }}>
@@TABLE@@
@@NOTE@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@RIGHT@@
        </Box>
    </Box>
""", "01", "推翻①：结构件级工具真空不存在 — 四份招标公告",
    "一手来源：客户公开招标公告 4 份 ｜ 讲稿 1.1 · 1分40秒", 5).replace('@@TABLE@@', tbl(
    ['采购方', '买了什么', '公告时间'], [
        ['奇瑞', 'Siemens Flotherm 三合一永久浮动许可 1 套（Flotherm + FlothermXT + Floefd），含安装部署、操作培训、12 个月售后', '2026-10-20'],
        ['TCL（茂佳）', 'COMSOL Multiphysics 永久授权 + Flotherm 永久授权两个包同时招，含并行计算许可', '2026-03-19'],
        ['河南科技大学', 'COMSOL 多物理场仿真软件，48 万元预算、单一来源', '2026-10-12'],
        ['天地科技', 'COMSOL，交货期合同签订后 30 天，须配 1 名有社保的技术服务人员', '2026-06-22'],
    ], [1, 3.4, 1.1], 250)).replace('@@NOTE@@', t('一手来源：奇瑞集团采购平台 ｜ MOKA 公众号寻源公告 ｜ 河南科技大学财务与资产管理部 ｜ 国电投电子商务平台', 13, C['faint'])).replace('@@RIGHT@@', "".join([
    card('TCL 点名要的能力', ul([
        '全尺度热分析（芯片→板级→整机→环境）',
        'ECAD / MCAD 双向接口',
        "<b style='color:#B07D1F'>与热测试数据自动校准接口 + 不确定性分析</b>",
        'VBA / Python 脚本',
    ], 14), accent=C['gold']),
    card('三个资质条件，我们一个都不满足', ul([
        'Siemens DISW 授权代理商',
        '近 3 年同行业销售及实施案例',
        'CAE 技术工程师团队 + 现场培训',
    ], 14) + t('→ 直客模式在头部客户处走不通', 14, C['red'], True), accent=C['red'], border='1px dashed #D8C0C0'),
]))

P[6] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.4', flexDirection: 'column', gap: '11px' }}>
@@TABLE@@
@@NOTE@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@RIGHT@@
        </Box>
    </Box>
""", "01", "推翻②：3.64 亿是排除法的靶子，不是我们的市场",
    "一手来源：A股 2025 年报研发费用 ｜ 讲稿 1.2 · 1分40秒", 6).replace('@@TABLE@@', tbl(
    ['公司', '2025 营收', '2025 研发费用', '研发费用率'], [
        ['星宇车灯 601799', '152.57 亿', '8.837 亿', '5.79%'],
        ['九州风神 874058', '10.53 亿（−11.66%）', '0.820 亿', '7.79%'],
        ['飞荣达 300602', '65.27 亿', '3.510 亿', '5.38%'],
        ['中石科技 300684', '18.35 亿', '1.018 亿', '5.55%'],
        ['思泉新材 301489', '—', '0.564 亿', '—'],
        ['合计', '', '14.75 亿', ''],
    ], [1.7, 1.5, 1.4, 1.1], 280)).replace('@@NOTE@@', t('法定披露（年报）｜ 算术可复核', 13, C['faint'])).replace('@@RIGHT@@', "".join([
    card('排除法的结论', ul([
        'IDC：2025 中国电子散热<b>仿真软件</b>市场 <b style="color:#B07D1F">3.64 亿元</b>',
        '若国内最有钱、最愿意买软件的这 5 家要撑起它，需占研发费 <b style="color:#8A1E1E">24.7%</b>',
        '一家硬件主业公司，把四分之一研发预算一次性砸在软件许可上 — 预算表上过不去',
    ], 15), accent=C['main']),
    card('所以 3.64 亿的主体不在我们能碰的范围', ul([
        '要么在军工院所、要么在主机厂、要么在海外 — 三类目前都摸不到',
        '★ 我现在给不出「我们能拿多少」：缺目标企业有效总数、可购买团队数、年度可执行支出、采购周期、赢单概率',
    ], 14), accent=C['red'], border='1px dashed #D8C0C0'),
]))

P[7] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@LEFT@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@RIGHT@@
        </Box>
    </Box>
""", "01", "推翻③：AI 已嵌进别人家的工具 — 我们在一个有玩家的赛道上",
    "一手来源：39 条 JD 原文词频 + 国际厂商公开案例 ｜ 讲稿 1.3 · 1分20秒", 7).replace('@@LEFT@@', "".join([
    card('39 条热设计 JD 逐条读原文', ul([
        'Icepak 出现率 <b>43.6%</b>；Flotherm 在多个岗位被写为「精通」',
        "<b style='color:#8A1E1E'>零脚本要求占 71.8%</b> — 市场要的不是「能自动化的 AI」",
        "4 条明确写「<b style='color:#B07D1F'>热阻网络建模</b>」— 客户自己有一套低成本方法论",
    ], 15), accent=C['main']),
    card('国际厂商：AI 已进既有工程链', ul([
        'PhysicsX × 西门子 — 用既有多物理场数据训练母线热模型',
        'Cadence Celsius + Optimality — 代理优化连到完整 CFD，交换机已有具名案例',
    ], 14), accent=C['sub']),
])).replace('@@RIGHT@@', "".join([
    card('这是坏消息', ul([
        '如果我们的卖点是「AI 快」，连赛道口都没进',
        '71.8% 的岗位零脚本要求 — 客户要的是「能把参数扫一遍、出可信结论的工具」',
    ], 15), accent=C['red'], border='1px dashed #D8C0C0'),
    card('这也是好消息', ul([
        '4 条 JD 写热阻网络 — 说明客户在用低成本方法解决大部分问题',
        "★ 我们的机会不是替换他们的工具，是<b style='color:#B07D1F'>接上他们的工具，再补上他们没有的那一段</b>",
    ], 15), accent=C['gold']),
    card('所以结论不是「AI 要来了」', t("是「AI 已经在别人家的工具里了」— 我们不是在和空白市场竞争", 15, C['ink'], True), accent=C['main'], bg=C['main'], tcolor='#FFFFFF'),
]))

P[8] = page("""    <Box style={{ flexDirection: 'row', gap: '20px', flex: '1' }}>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '11px' }}>
@@L1@@
@@L2@@
@@L3@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '11px' }}>
@@R1@@
@@R2@@
@@R3@@
        </Box>
    </Box>
""", "01", "我顺手纠了自己三条数据问题 — 这一段比前面三条更重要",
    "一手来源：半年报 / 国能发科技〔2026〕34 号 ｜ 讲稿 1.4 · 1分20秒", 8).replace('@@L1@@', t('① A 股「液冷收入占比」基本不能用', 16, C['ink'], True)).replace('@@L2@@', tbl(
    ['标的', '被广泛引用', '真实口径'], [
        ['科创新源 300731', '创源智热 +1,239.27%', '742.28 万元，占营收 1.44%；当期净利 −567.94 万'],
        ['鸿富瀚 301086', '散热产品 18.3%', '含热管/VC/风冷，冷板未单列；1.85 亿是含税订单额'],
        ['高澜股份 300499', '热管理 42.57%', '含储能，非纯数据中心液冷；毛利率仅 11.83%'],
        ['思泉新材 301489', '—', '完全未披露'],
    ], [1.2, 1.4, 2.6], 200, 14)).replace('@@L3@@', t('★ 整个 A 股只有一家能算出真实液冷收入占比，而它是亏损的，占比 1.44%', 14, C['red'], True)).replace('@@R1@@', t('② 「国家要求 100% 液冷」是误传', 16, C['ink'], True)).replace('@@R2@@', card(
    '高澜 2026 半年报原文称政策要求「100% 采用液冷」，成文 2026 年 5 月',
    t('我逐字核对国能发科技〔2026〕34 号（成文 2026-04-08）：<br/>❌ 没有「100%」　❌ 没有「万架规模」　❌ 没有「存量风冷改造」<br/>真实硬约束只有两条：发改环资〔2024〕970 号 PUE ≤ 1.25（枢纽 ≤ 1.2）；工信部「十五五」到 2030 年新建大型超大型 PUE < 1.2', 14, C['ink']),
    accent=C['red'], border='1px dashed #D8C0C0')).replace('@@R3@@', t('③ 客户清单两个分类错误', 16, C['ink'], True) + ul([
    '紫竹高科（原威尔泰）— 主业已变锂电池铝塑膜，<b>应剔除出散热池</b>',
    '东山精密 — 主营含电子电路，<b>旧清单业务分类不符</b>',
], 14))

P[9] = page("""    <Box style={{ flexDirection: 'row', gap: '20px', flex: '1' }}>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "01", "推翻带来的三个直接后果 — 后面所有结论都从这里长出来",
    "本页为讲稿 1.x 的收敛页 ｜ 无新增数据", 9).replace('@@L@@', "".join([
    card('后果一：不能再靠「他们没工具」卖', t('工具真空被推翻后，剩下的唯一理由是<b style="color:#B07D1F">闭环</b>和<b style="color:#B07D1F">可签字</b> — 这两件事我们代码库里已经有。', 15), accent=C['main']),
    card('后果二：客户清单要按「有没有台架」重排', t('现在的 57 家是按「车灯厂 / 散热器厂」划的，天然漏掉了没有台架的那一半 — 而那才是我们的客户。', 15), accent=C['main']),
])).replace('@@R@@', "".join([
    card('后果三：直客模式要先解决资质问题', t('头部客户的三个资质条件我们一个都不满足 — 要么走代理体系，要么先做别人不做的那一段。', 15), accent=C['red'], border='1px dashed #D8C0C0'),
    card('所以这三条推翻不是坏消息', ul([
        '它们把「做什么」从猜变成了选',
        '每一条推翻都指向一个具体动作，而不是一句感慨',
    ], 15), accent=C['green']),
]))

P[10] = section("02", "真正的问题是什么",
    "前三条推翻之后，剩下的真问题浮出来了。这个问题比「卖什么软件」重要得多。",
    [("真竞品不是 Flotherm", "是「什么都不做」，价格为零"),
     ("客户缺的是台架", "没有台架的那一半，仿真是唯一可选项"),
     ("雇主买的是闭环", "从仿真到实测、再到模型修正的一条工作流")],
    10, "二段：8 分钟")

P[11] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.2', flexDirection: 'column', gap: '13px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "02", "真竞品是「没有仿真」这个选项 — 它价格为零",
    "一手来源：Electronics Cooling 2011 ｜ 讲稿 2.1 · 1分30秒", 11).replace('@@L@@', "".join([
    t('客户心里有三级替代账', 17, C['ink'], True),
    card('① Excel 热阻网络 + 加余量设计', t('成本近乎为零，但有规模天花板', 14, C['muted']), accent=C['sub']),
    card('② 花钱做台架', t('真实但要预算、要人、要时间', 14, C['muted']), accent=C['sub']),
    card('③ 什么都不做', t('价格为零 ← 这才是真正的对手', 15, C['red'], True), accent=C['red'], bg='#FDF6F6'),
    t('★ 我们所有功能对比表都打错了战场。', 16, C['gold'], True),
])).replace('@@R@@', "".join([
    card('Excel 热阻网络的规模天花板', ul([
        '<b>10 个节点 = 45 个热阻</b>',
        '<b>20 个节点 = 190 项</b>',
    ], 16) + t('Ross Wilcoxon, <i>Electronics Cooling</i> 2011：超过这个量级「录入成本很可能大到收益被压过」', 13, C['faint']), accent=C['main']),
    card('这给了我们一个极其具体的定位', t('我们的产品单位不是「一个 AI 仿真平台」，<br/>是<b style="color:#B07D1F">客户 Excel 撑不住之后接上的那一步</b>。', 16, C['ink'], True), accent=C['gold']),
]))

P[12] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "02", "客户缺的是台架，不是软件 — 工具真空只对一半人成立",
    "一手来源：工程师一手自述 ｜ 讲稿 2.2 · 2分钟 · 本次最重要发现", 12).replace('@@L@@', "".join([
    card('一位 10 年以上经验的散热工程师', t('「有一整套的热测试环境的公司不多，<b style="color:#8A1E1E">根本没有条件去测试、验证</b>。」', 16, C['ink'], True), accent=C['red'], bg='#FDF6F6'),
    card('另一位同行', t('「工作十多年来，只有一项产品的散热细节设计是跑在 EE/ME 前面。真悲哀～～～也难怪做散热的愈來愈不值錢了。」', 16, C['ink'], True), accent=C['red'], bg='#FDF6F6'),
])).replace('@@R@@', "".join([
    card('把两句话放在一起，逻辑就通了', ul([
        '<b>有台架的公司</b> — 台架是唯一硬标准',
        '<b>没有台架的公司</b> — 仿真不是「更好用的工具」，是<b style="color:#B07D1F">唯一可选项</b>',
    ], 15), accent=C['main']),
    card('后者才是我们的客户', ul([
        '一直被忽略，因为<b>既不在上市公司名单里，也不在行业展会名录里</b>',
        "★ 客户画法要改：原按行业分（车灯厂/散热器厂），<b style='color:#B07D1F'>现按「有没有台架」分</b>",
    ], 15), accent=C['gold']),
    card('怎么找？', t('看招标文件里有没有「热测试」「温升测试」「台架」——<br/>有台架的会公开写测试要求；没有台架的，只会写「仿真」「热分析」「温度场」。', 15, C['ink']), accent=C['sub']),
]))

P[13] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "02", "雇主买的是闭环，不是一个软件 — 而闭环要靠「敢签字」来兑现",
    "一手来源：JD 原文 + 工程师一手自述 ｜ 讲稿 2.3 · 1分40秒", 13).replace('@@L@@', "".join([
    t('几乎每一条甲方 JD 都写着同一类话', 17, C['ink'], True),
    card('原文摘录', ul([
        '「形成仿真-实测闭环迭代」',
        '「根据测试结果校正仿真模型」',
        '「对比仿真与实测数据，修正仿真模型」',
        '「仿真+测试双轮驱动」',
    ], 15), accent=C['sub']),
    t('★ 所以我们的产品单位不是「一个软件」，是<b style="color:#B07D1F">一条从仿真到实测、再到模型修正的闭环工作流</b>。Excel 原理上做不到。', 16, C['ink'], True),
])).replace('@@R@@', "".join([
    card('那客户凭什么签字？靠一份工程师自己发明的文件', t('「任何热仿真报告，必须附带一份<b style="color:#B07D1F">《参数真实性声明》</b>……这份声明，比仿真云图本身更有价值。」', 15, C['ink'], True), accent=C['gold']),
    card('他同时披露了一个我们必须知道的数', ul([
        'Rθsa 标称 <b>0.35 ℃/W</b>',
        '整机实测 <b style="color:#8A1E1E">1.8 ℃/W</b>',
        '★ <b>差 5 倍</b>',
    ], 15), accent=C['red'], border='1px dashed #D8C0C0'),
    card('所以交付物必须包含可追溯的不确定度边界，而不是一张漂亮的温度云图', t('而且这对我们是顺风 — TCL 的招标技术要求里明确写了要「自动校准 + 不确定性分析」。', 14, C['muted']), accent=C['green']),
]))

P[14] = page("""    <Box style={{ flexDirection: 'column', gap: '13px', flex: '1' }}>
        {t('客户不是一个组织，是四个互不信任的人', 17, C['ink'], True)}
        {tbl(['角色', '他要什么', '他怕什么', '会不会签你的报告'], [
            ['热设计工程师', '快速出一个站得住的结果', '被硬件/结构挑战、被老板追问', '★ 唯一的实际签字人'],
            ['结构工程师', '尽量少改结构', '改结构 = 改模具 = 延期', '不会'],
            ['硬件工程师', '少改降额方案', '降规格 = 砍性能', '不会'],
            ['签字/评审的 leader', '结论可追溯、别背锅', '出事被追责、被审计', '★★ 真正的决策人'],
        ], [1.3, 1.7, 1.8, 1.5], 210)}
        <Box style={{ flexDirection: 'row', gap: '20px', flex: '1' }}>
            <Box style={{ flex: '1', flexDirection: 'column', gap: '10px', padding: '16px', border: '1px solid #D5D9DF', borderRadius: '6px' }}>
                {t('华为的一条真实内部对话', 15, C['ink'], True)}
                {t('硬件工程师：「我仿过了？」／「我用脑袋仿过了，你过不了」', 15, C['ink'], True)}
            </Box>
            <Box style={{ flex: '1.3', flexDirection: 'column', gap: '10px', padding: '16px', background: '#193B5B', borderRadius: '6px' }}>
                {t('卡点常常不是缺工具', 15, '#C6D5E2', True)}
                {t('是热设计在概念设计阶段就拿不到 3D 结构图、元器件布局和功耗 — 人家还没给。行业里管这叫「信息时间差」。', 15, '#FFFFFF', True, 1.5)}
                {t('★ 所以访谈不能问「你要什么功能」，要问「你在哪个环节没有别人给你的输入」', 14, '#C6D5E2')}
            </Box>
        </Box>
    </Box>
""", "02", "四个互不信任的人 — 卡点不在工具，在「信息时间差」",
    "一手来源：甲方 JD 原文 + 华为内部对话引述 ｜ 讲稿 2.4 · 1分30秒", 14)

P[15] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.2', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "02", "我们客户里的两家是标准起草单位 — 高杠杆，不在销售动作里",
    "一手来源：GB/T 标准起草单位名单 ｜ 讲稿 2.5 · 1分钟", 15).replace('@@L@@', "".join([
    card('GB/T 8446.2-2022《电力半导体器件用散热器 第2部分：热阻和流阻测量方法》', ul([
        '起草单位含 <b>广州高澜</b>、<b>祥博传热</b>',
    ], 15), accent=C['main']),
    card('GB/T 48023-2026《数据中心冷板式液冷系统技术规范》（80 多家）', ul([
        '起草单位含 <b>广州高澜</b>、<b>深圳英维克</b>、<b>祥博传热</b>、<b>东莞市立敏达</b>',
    ], 15), accent=C['main']),
])).replace('@@R@@', "".join([
    card('英维克是我们清单第 57 家', t('★ 这两家不是潜在客户，是<b style="color:#B07D1F">标准制定者</b>。', 18, C['ink'], True), accent=C['gold']),
    card('打法必须变', ul([
        '不是卖软件给它们，是<b>跟它们一起把判据写进标准</b>',
        '这比任何销售动作都高杠杆 — 下一轮招标的技术条款，是标准起草人写的',
        '★ 如果我们的《参数真实性声明》能变成标准的一部分，那就不只是一个产品的卖点，是整个类别的验收语言',
    ], 15), accent=C['green']),
]))

P[16] = section("03", "市场与钱在哪",
    "这一段我加了一层投资视角的校正，因为不校正会得出方向相反的结论。",
    [("池子的边界", "3.64 亿不是目标，是排除法的靶子"),
     ("坐标系要换", "器件级 → 机柜级液冷，漏算一半价值"),
     ("利润池在材料与连接", "整机集成增收不增利，客户没软件预算")],
    16, "三段：7 分钟")

P[17] = page("""    <Box style={{ flexDirection: 'column', gap: '13px', flex: '1' }}>
@@TABLE@@
        <Box style={{ flexDirection: 'row', gap: '20px', flex: '1' }}>
@@B1@@
@@B2@@
        </Box>
    </Box>
""", "03", "池子的边界：3.64 亿该怎么用 — 它是靶子，不是目标",
    "一手来源：IDC 官网正文（报告原文未获取）+ A股年报 ｜ 讲稿 3.1 · 2分钟", 17).replace('@@TABLE@@', tbl(
    ['数据对象', '数字', '能支持什么', '不能支持什么', '等级'], [
        ['2025 中国电子散热仿真软件市场', '3.64 亿元', '判断特定软件赛道量级', '不是散热器/液冷硬件总市场；★ 不是我们的池子', '🟡'],
        ['5 家 A 股散热企业 2025 研发费用', '14.75 亿元', '排除法判定池子归属', '—', '🅐'],
        ['3.64 ÷ 14.75', '24.7%', '撑不住这个池子', '—', '🅐'],
        ['现有客户工作簿', '57 条线索', '公司/产品/地域/触达底表', '无采购证据，不能称 57 个有效买家', '🅐'],
        ['岗位原稿 / 采购原稿', '44 展示行 / 19 项目', '需求与预算的回源入口', '不是已复核合同，不是当前预算', '🅐'],
    ], [2.3, 1.2, 1.8, 2.5, 0.6], 250, 14)).replace('@@B1@@', """            <Box style={{ flex: '1.2', flexDirection: 'column', gap: '10px', padding: '18px', background: '#193B5B', borderRadius: '6px' }}>
                {t('★ 3.64 亿不是我们的目标，是我们的靶子', 18, '#FFFFFF', True)}
                {t('反向验证：不是问「这个市场多大」，而是问「如果它是真的，那它得由谁买？这些买家买得起吗？」', 15, '#C6D5E2', False, 1.5)}
            </Box>""").replace('@@B2@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '10px', padding: '18px', border: '1px dashed #D8C0C0', borderRadius: '6px' }}>
                {t('我现在给不出「我们能拿多少」', 16, '#8A1E1E', True)}
                {t('缺五个参数：目标企业有效总数、可购买团队数、年度可执行支出、采购周期、赢单概率。给一个数是编的。', 14, '#5B6B7B')}
            </Box>""")

P[18] = page("""    <Box style={{ flexDirection: 'column', gap: '13px', flex: '1' }}>
@@T1@@
@@T2@@
@@T3@@
@@T4@@
    </Box>
""", "03", "坐标系要换：器件级 → 机柜级 — 且型号里的 kW 不等于任何工况",
    "一手来源：台达官方规格页 ｜ 讲稿 3.2 + 4.4 · 1.5分钟", 18).replace('@@T1@@', tbl(
    ['', '旧坐标系', '新坐标系'], [
        ['机柜功率', '风冷上限约 20 kW', '当前 AI 训练机柜 100 kW+，下一代 130–140 kW'],
        ['卖法', '卖件，元/件，比价', '卖系统，元/kW、元/柜，集采入围'],
        ['技术前沿', '翅片优化', '冷板—CDU—管路—冷却液—控制'],
        ['隐含漏算', '只算材料件', '★ 漏掉 CDU、管路、快接、冷却液、调试运维 — 常占液冷系统价值一半以上'],
    ], [1.1, 2.2, 3.4], 190)).replace('@@T2@@', t('★ 如果拿 2025 年的结构件市场去推 2028 年的结论，方向是相反的。', 16, C['gold'], True)).replace('@@T3@@', t('一个行业级误读：型号里的 kW 不等于任何工况下的能力', 16, C['ink'], True)).replace('@@T4@@', tbl(
    ['台达 GoCool-1500', '散热容量', '逼近温差', '二次流量', '比流量'], [
        ['', '1500 kW', '6℃', '1500 L/min', '1.0 L/min/kW'],
        ['', '1375 kW', '6℃', '1650 L/min', '1.2 L/min/kW'],
        ['', '1250 kW', '5℃', '1500 L/min', '1.2 L/min/kW'],
        ['同一型号', '1016 kW', '4℃', '1524 L/min', '1.5 L/min/kW'],
    ], [1.4, 1.2, 1.1, 1.3, 1.4], 175, 14))

P[19] = page("""    <Box style={{ flexDirection: 'column', gap: '13px', flex: '1' }}>
@@TABLE@@
        <Box style={{ flexDirection: 'row', gap: '20px', flex: '1' }}>
@@B1@@
@@B2@@
        </Box>
    </Box>
""", "03", "液冷高增长 ≠ 液冷赚钱 — 利润在材料与连接，不在整机集成",
    "一手来源：2026 半年报 ｜ 讲稿 3.3 · 2分钟", 19).replace('@@TABLE@@', tbl(
    ['环节', '公司', '2026H1 营收', '同比', '扣非归母', '同比'], [
        ['材料/散热', '飞荣达 300602', '37.09 亿', '+28.64%', '2.60 亿', '+91.30%'],
        ['连接器', '鼎通科技 688668', '10.29 亿', '+31.17%', '1.75 亿', '+62.73%'],
        ['液冷设备', '高澜股份 300499', '4.94 亿', '+18.16%', '0.246 亿', '+37.86%'],
        ['导热材料', '中石科技 300684', '8.28 亿', '+10.66%', '1.33 亿', '+19.96%'],
        ['整机集成', '英维克 002837', '30.16 亿', '+17.24%', '1.75 亿', '−13.22%'],
        ['浸没式', '曙光数创 920808', '—', '—', '亏损 7,340.41 万', '—'],
    ], [1.1, 1.6, 1.2, 1.0, 1.4, 1.0], 230, 14)).replace('@@B1@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '10px', padding: '18px', background: '#193B5B', borderRadius: '6px' }}>
                {t('★ 越靠近材料、介质、连接，毛利越稳；越靠近整机集成，越增收不增利', 16, '#FFFFFF', True, 1.4)}
                {t('英维克自己说机房温控毛利率在下降。曙光数创的浸没式业务还没到贡献利润的阶段。', 14, '#C6D5E2')}
            </Box>""").replace('@@B2@@', """            <Box style={{ flex: '1.15', flexDirection: 'column', gap: '10px', padding: '18px', border: '1px solid #D5D9DF', borderRadius: '6px' }}>
                {t('这条直接改写「卖给谁」', 16, '#242D36', True)}
                {t('如果客户是液冷集成商，他今年正被毛利率压着，<b style="color:#8A1E1E">没有软件预算</b>。', 14, '#242D36', True)}
                {t('有钱的是材料厂、连接器厂、部件厂 — 他们的增长来自<b style="color:#B07D1F">用量</b>，不是来自项目。', 14, '#242D36', True)}
                {t('⚠ 边界：这是半年报现象，不是长期规律，集成规模化后毛利可能修复', 13, '#8A97A5')}
            </Box>""")

P[20] = page("""    <Box style={{ flexDirection: 'column', gap: '13px', flex: '1' }}>
@@TABLE@@
        <Box style={{ flexDirection: 'row', gap: '20px', flex: '1' }}>
@@B1@@
@@B2@@
        </Box>
    </Box>
""", "03", "纯正标的已被产业资本扫空 — 留给我们的是小厂，不是二级市场",
    "一手来源：收购方官方公告 ｜ 讲稿 3.4 · 1分钟", 20).replace('@@TABLE@@', tbl(
    ['时间', '交易', '对价', '倍数'], [
        ['2025-11', 'Vertiv 收 PurgeRite', '约 10 亿美元', '10.0× 2026E EBITDA'],
        ['2025-11 公告 / 2026-03 交割', 'Eaton 收 Boyd Thermal', '95 亿美元', '22.5× 2026E 调整后 EBITDA'],
        ['2026-03', 'Ecolab 收 CoolIT', '约 47.5 亿美元', '29× NTM / 24× 2027E'],
        ['2026-08', 'nVent 收 Maverick Power', '17.5 亿美元', '11.5× 2026E EBITDA'],
        ['2026-02', 'Trane 收 LiquidStack', '未披露', '未披露'],
        ['2026-06', '春秋电子收 Asetek', '≤5.47 亿丹麦克朗', '已完成 100%，退市'],
    ], [1.7, 1.7, 1.4, 1.9], 230)).replace('@@B1@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '9px', padding: '16px', border: '1px dashed #D8C0C0', borderRadius: '6px' }}>
                {t('★ 倍数必须标锚年份，否则整张可比表是错的', 15, '#8A1E1E', True)}
                {t('Boyd 22.5× 锚在 2026 年预期 EBITDA 上。若用 2025 年实际营收算，会得出 8.6–9.5× — 差 1.5 倍。倍数和业务纯度高度相关，跟增速不相关：Boyd 增速 70%+，却低于 CoolIT 的 29×。', 13, '#5B6B7B')}
            </Box>""").replace('@@B2@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '9px', padding: '16px', background: '#193B5B', borderRadius: '6px' }}>
                {t('国内已被扫空', 15, '#C6D5E2', True)}
                {t('五洋自控 6.81 亿收柯斯宇、金富 5.71 亿、领益 8.75 亿收立敏达、奕东 6120 万、捷邦收恒钜 — 都没了。', 14, '#FFFFFF')}
                {t('★ 纯正液冷标的在 A 股基本不存在了，只剩 Vertiv 和台系奇鋐、双鸿。若我们走并购，未被收购的冷板/结构件/快接头小厂才是标的池（柯斯宇、卓晖、联益、恒钜 — 从并购公告反推出来的）。', 14, '#C6D5E2')}
            </Box>""")

P[21] = section("04", "我们进不去的那道门",
    "这是本次调研最意外的发现，也最影响我们能不能做直销。",
    [("头部客户三个资质条件", "我们一个都不满足，直客走不通"),
     ("但同一个公告里", "藏着「自动校准 + 不确定性分析」的真需求"),
     ("采购预算量级", "单套软件百万级封顶，决定先做服务")],
    21, "四段：5 分钟")

P[22] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.25', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "04", "头部客户的三个资质条件，我们一个都不满足 — 但机会在同一个公告里",
    "一手来源：TCL 寻源公告原文 ｜ 讲稿 4.1–4.2 · 3分30秒", 22).replace('@@L@@', "".join([
    t('TCL（茂佳科技）2026-03-19 寻源公告 — 国内最完整的一份「热仿真客户验收标准清单」', 15, C['ink'], True),
    tbl(['客户要的能力', '我们的状态'], [
        ['全尺度热分析（芯片→板级→整机→环境）', '部分'],
        ['ECAD / MCAD 双向接口', '部分'],
        ['SmartParts 参数化库', '部分'],
        ['★ 与热测试数据自动校准接口 + 不确定性分析', '我们有，且不公开'],
        ['VBA / Python 脚本', '有'],
    ], [2.6, 1.6], 200, 14),
    t('一手来源：MOKA 公众号寻源公告', 13, C['faint']),
])).replace('@@R@@', "".join([
    card('资质门槛（我们全不满足）', ul([
        'Siemens DISW 授权代理商',
        '近 3 年同行业销售及实施案例',
        'CAE 技术工程师团队 + 现场培训',
    ], 14) + t('→ 直客模式在头部客户处走不通', 15, C['red'], True), accent=C['red'], border='1px dashed #D8C0C0'),
    card('但我们的位置在这里', t('Flotherm / Icepak 解决<b>「算得准」</b>，<br/>客户真正卡住的是<b style="color:#B07D1F">「算完怎么敢签」</b>。<br/>★ 我们不替换他们的工具，我们补上从仿真到签字的那一段。', 15, C['ink'], True), accent=C['green'], bg=C['main'], tcolor='#FFFFFF'),
]))

P[23] = page("""    <Box style={{ flexDirection: 'column', gap: '13px', flex: '1' }}>
@@TABLE@@
        <Box style={{ flexDirection: 'row', gap: '20px', flex: '1' }}>
@@B1@@
@@B2@@
        </Box>
    </Box>
""", "04", "采购预算量级：单套软件百万级封顶 — 这决定了先做服务",
    "一手来源：5 份采购公告原文 ｜ 讲稿 4.3 · 1分30秒", 23).replace('@@TABLE@@', tbl(
    ['采购方', '买什么', '金额', '时间'], [
        ['南方电网科学研究院', '全自主化多物理场仿真软件', '90 万元（最高限价）', '2026-09-11'],
        ['中国电子技术标准化研究院', '半导体和高功率器件用高性能热界面材料', '100 万元', '2026-10-30'],
        ['一汽 P701', 'P701 项目热管理性能 CFD 仿真技术采购', '22.8 万元（不含税估价）', '最迟 2028-04-30'],
        ['清华大学', '液冷板组件及热测试载具', '18 万元（最高限价）', '清采比选 20261125'],
        ['某部（折叠翼无人机）', '热分析与处理', '9 万元', '2024'],
    ], [1.9, 2.6, 1.6, 1.4], 210, 14)).replace('@@B1@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '10px', padding: '18px', background: '#193B5B', borderRadius: '6px' }}>
                {t('★ 这给我们的软件形态定了天花板', 17, '#FFFFFF', True)}
                {t('国家级研究院买一套多物理场软件的全价是 90 万。在这个量级上，一次失败的交付就吃光全部毛利。', 15, '#C6D5E2')}
                {t('所以 D2 的答案是被数据推出来的：先做服务，不是先做软件。', 15, '#FFFFFF', True)}
            </Box>""").replace('@@B2@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '10px', padding: '18px', border: '1px solid #D5D9DF', borderRadius: '6px' }}>
                {t('清华那份液冷板测试载具 —「可签字」长什么样', 15, '#242D36', True)}
                {t('冷板设计热负荷 700–2000 W ｜ 8 卡系统满负荷 16 kW ｜ 要求提供流量—压降曲线（ΔP–Q）与流量—热阻曲线（Rth–Q）作为基准数据 ｜ 满负荷连续稳定运行 ≥ 1 h', 13, '#5B6B7B')}
                {t('★ 客户在招标文件里把验收字段写死了 — 我们的交付物模板应该直接长成这个样子', 14, '#B07D1F', True)}
            </Box>""")

P[24] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.15', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "05", "产品定义错在哪：k=0.5 意味着我们在解上一代材料的问题",
    "一手来源：技术长文 + 客户量产对标数 ｜ 讲稿 5.1 · 2分30秒", 24).replace('@@L@@', "".join([
    card('我们的对外 k 值：0.5 W/(m·K)', t('这个数落在<b>未改性聚合物基体</b>的水平 — 传统聚合物基体本征导热系数 0.1–0.5，本质是热绝缘体。', 15), accent=C['red']),
    tbl(['类型', '导热系数 W/(m·K)', ''], [
        ['传统聚合物基体', '0.1–0.5', '★ 我们在这'],
        ['绝缘型商品化（Al₂O₃/BN/AlN）', '1.0–5.0，顶尖复配 8–10', '客户已在用'],
        ['导电型（石墨/CNT/金属粉）', '5–20', '客户已在用'],
    ], [2.4, 1.9, 1.2], 165, 14),
    card('技术长文直接点名了这个错误', t('「把填料本征 λ（AlN 170–320）直接写成导热塑料可达值」是概念混淆。', 14), accent=C['sub']),
])).replace('@@R@@', "".join([
    card('这不是精度问题，是产品定义错位', t('k=0.5 意味着我们在解「上一代材料」的问题，<br/>而客户问的是<b style="color:#B07D1F">「导热塑料能不能替掉压铸铝」</b>。', 15, C['ink'], True), accent=C['gold']),
    card('客户已经有现成的对标数字了', t('替换压铸铝后常温温升仅增加 <b style="color:#B07D1F">3.3 ℃</b>、重量降 <b style="color:#B07D1F">30%</b>', 18, C['ink'], True) + t('★ 这就是我们的验收标准原型。目标不是「误差小于 2%」，是在客户自己的工况下把温升差和重量差算到 3.3℃ 和 30% 附近，并且能签字。（🟡 单点来源，需一手验证）', 13, C['muted']), accent=C['green']),
    card('两个必须说的判断', ul([
        '<b>主指标要换</b> — 散热是离散决策，主指标必须是<b>设计决策翻转率</b>，不是 L2 相对误差',
        '<b>成本结构决定不能卖软件给集成商</b> — 散热件成本：原材料 60–65%、制造 25–30%、研发 10–15%',
    ], 14), accent=C['main']),
]))

P[25] = page("""    <Box style={{ flexDirection: 'column', gap: '14px', flex: '1' }}>
@@TABLE@@
        <Box style={{ flexDirection: 'row', gap: '20px', flex: '1' }}>
@@B1@@
@@B2@@
        </Box>
    </Box>
""", "05", "我们的位置：算完敢签字 — 三个证据指向同一块空地",
    "本页为讲稿 5.2 的收敛页 ｜ 无新增数据", 25).replace('@@TABLE@@', tbl(
    ['层次', '谁在做', '我们的位置'], [
        ['算得快', '云、GPU、并行调度', '❌ 不是我们的战场'],
        ['算得准', 'Flotherm、Icepak、Ansys', '❌ 四重锁死：工具习惯 + 生态集成 + 代理商体系 + 存量模型库'],
        ['★ 算完敢签字', '没人系统性做', '✅ 我们的位置'],
    ], [1.2, 1.9, 3.4], 175, 15)).replace('@@B1@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '11px', padding: '18px', background: '#193B5B', borderRadius: '6px' }}>
                {t('★ 这张图是整个汇报的收敛点', 17, '#FFFFFF', True)}
                {t('「算得快」是云厂商的战场，「算得准」是专业 CAE 的护城河，<b style="color:#F0C060">「算完敢签字」是这两边之间那块没人系统占的地</b>。', 15, '#C6D5E2')}
            </Box>""").replace('@@B2@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '10px', padding: '18px', border: '1px solid #D5D9DF', borderRadius: '6px' }}>
                {t('三块证据都指向同一个位置', 15, '#242D36', True)}
                {ul([
                    '71.8% 的 JD <b>零脚本要求</b> — 客户要的不是 AI 自动化，是可信结论',
                    'TCL 招标点名<b>「自动校准 + 不确定性分析」</b> — 有明文出处的真需求',
                    '《参数真实性声明》<b>比云图更有价值</b> — 客户工程师自己说的',
                ], 14)}
                {t('★ 产品形态 = 一份「带不确定度边界的热设计决策包」', 15, '#B07D1F', True)}
            </Box>""")

P[26] = page("""    <Box style={{ flexDirection: 'column', gap: '13px', flex: '1' }}>
@@TABLE@@
        <Box style={{ flexDirection: 'row', gap: '20px' }}>
@@B1@@
@@B2@@
        </Box>
    </Box>
""", "06", "五件我还不知道的事 — 这是本报告的边界，不是遗漏",
    "讲稿 六 · 2分钟 ｜ 公开渠道查不到，我试过了", 26).replace('@@TABLE@@', tbl(
    ['#', '我还不知道的', '为什么重要', '需要什么才能知道'], [
        ['1', '客户内部的热仿真/试验预算金额', '决定我们能收多少钱', '访谈 + 看预算科目'],
        ['2', '导热塑料在车灯/板卡的真实渗透率', '决定市场多大', '只有客户能说；现在只有「部分方案已量产」的企业自述'],
        ['3', '★ 我方 k=0.5 的案例到底是改性料还是未改性基体', '★ 决定产品叙事本身', '回代码库和案例库核对材料牌号'],
        ['4', '「客户不用仿真」被推翻后，客户真正的门槛是什么', '决定我们卖什么', '12 家探索性访谈'],
        ['5', '「永久许可 + 代理商」体系下，我们的准入条件和成本', '决定能不能做直销', '问西门子中国代理渠道'],
    ], [0.5, 2.7, 1.7, 2.6], 245, 14)).replace('@@B1@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '9px', padding: '16px', border: '1px dashed #D8C0C0', borderRadius: '6px' }}>
                {t('★ 第 3 条我特别标一下 — 它可能反过来推翻上一页的结论', 15, '#8A1E1E', True)}
                {t('如果我们的 k=0.5 其实对应的是改性料，产品定义错位这个判断就要重写。', 14, '#5B6B7B')}
            </Box>""").replace('@@B2@@', """            <Box style={{ flex: '1', flexDirection: 'column', gap: '9px', padding: '16px', border: '1px solid #D5D9DF', borderRadius: '6px' }}>
                {t('另外两条纪律', 15, '#242D36', True)}
                {t('· IDC 3.64 亿与 14.9% 份额：拿到官网正文，报告原文未获取，一直标「二手转述」<br/>· Vertiv 今天盘前发 Q3 财报，我的材料止于 Q2 — 待发布事件没拿旧数充数，标了「待验证」', 13, '#5B6B7B')}
            </Box>""")

P[27] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.2', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "07", "请您拍两件事：做哪一段 · 卖什么形态",
    "讲稿 D1 / D2 · 1分10秒", 27).replace('@@L@@', "".join([
    card('D1　这条线做不做，先做哪一段？', ul([
        '液冷系统集成 — <b style="color:#8A1E1E">不做</b>：增收不增利，客户没软件预算',
        '浸没式 — <b style="color:#8A1E1E">不做</b>：工质受 PFAS 监管，重资产重合规；曙光数创还亏着',
        '★ 结构件 + 材料替代 — <b style="color:#2F6B4F">做，先做这个</b>：客户已有对标数（+3.3℃ / −30%），我们有可签字的不确定度能力',
    ], 15), accent=C['main']),
    card('⚠ 请同时授权一件事', t('允许我按「有没有台架」重排客户清单 — 现在这 57 家是按行业分的，重排后名单会变。', 14, C['ink']), accent=C['gold'], border='1px dashed #C3CDD6'),
])).replace('@@R@@', "".join([
    card('D2　卖什么形态？', ul([
        '<b>第一阶段</b>　付费设计评估服务（范围固定、验收明确）',
        '<b>第二阶段</b>　重复任务和数据接口稳定后，软件许可',
        '<b>第三阶段</b>　只有客户真需要隔离部署、运维和采购时才做硬件盒',
    ], 15), accent=C['main']),
    card('★ 用服务换证据，用软件换规模，硬件盒不主动推', t('这个顺序是被 90 万那个数推出来的 — 在这个量级上，一次失败的交付就吃光全部毛利。必须先有服务的验收记录，才敢谈软件。', 14, C['muted']), accent=C['gold'], bg=C['main'], tcolor='#FFFFFF'),
]))

P[28] = page("""    <Box style={{ flexDirection: 'row', gap: '22px', flex: '1' }}>
        <Box style={{ flex: '1.15', flexDirection: 'column', gap: '12px' }}>
@@L@@
        </Box>
        <Box style={{ flex: '1', flexDirection: 'column', gap: '12px' }}>
@@R@@
        </Box>
    </Box>
""", "07", "D3：押一个三方盲测 — 以及三条我先写死的止损线",
    "讲稿 D3 · 30秒 ｜ 附录 B：30 天执行表", 28).replace('@@L@@', card(
    'D3　下一个 30 天押哪一个可证伪动作？',
    ul([
        '拿客户过去 <b>3–6 个月已经做完的项目</b>，把结果藏起来，我们先预测',
        '我方结果与既有工具结果<b>混合编号</b>，交给 <b>≥5 名资深工程师盲分辨</b>',
        '最后<b>客户工程师签字确认</b>，我方方法负责人也签，写明「哪些工况不适用」',
    ], 15) + t('★ 这是唯一能同时证明技术有效和客户愿签的动作。成本是零额外研发 — 它需要的是 CEO 授权我们去找客户要历史项目数据。', 14, C['gold'], True),
    accent=C['main'])).replace('@@R@@', "".join([
    card('三条止损线 — 我先写死，避免我们自欺', ul([
        '拿不到 <b>3 家</b>以上历史项目数据 → <b style="color:#8A1E1E">模式不成立</b>，回到纯研究',
        '12 家访谈里不到 <b>6 家</b>能拿出近 12 个月的具体项目 → <b style="color:#8A1E1E">不据口头抱怨立项</b>，重做细分',
        '3 家都说「没有软件预算」 → <b style="color:#8A1E1E">卖软件直接判不成立</b>，主线改硬件盒 + 交付',
    ], 14), accent=C['red'], border='1px dashed #D8C0C0'),
    card('★ 一个必须说明的统计上限', t('<b style="color:#F0C060">3 次零失败，只能证明失败率低于 63%</b>。<br/>要证明低于 10%，需要 <b>30 次独立任务</b>零失败。<br/>★ 我要跟您要 3 家，是为了让模式成立；我要跟您说 30 次，才是让结论成立。这是两件事。', 14, '#FFFFFF', True), accent=C['main'], bg=C['main'], tcolor='#FFFFFF'),
]))

P[29] = """<Slide style={{
    width: '1280px',
    height: '720px',
    padding: '56px 60px',
    background: '#FFFFFF',
    flexDirection: 'column',
    justifyContent: 'space-between',
}}>
    <Box style={{ flexDirection: 'column', gap: '24px' }}>
        <Box style={{ flexDirection: 'row', alignItems: 'center', gap: '14px' }}>
            <Box style={{ width: '44px', height: '6px', background: '#B07D1F' }} />
            <Text style={{ fontSize: '16px', color: '#7896B2', letterSpacing: '3px' }}>结论</Text>
        </Box>
        <Text style={{ fontSize: '40px', fontWeight: 'bold', color: '#193B5B', lineHeight: '1.3', maxWidth: '1080px' }}>
            这一周最有价值的产出不是那些市场数字 ——
            <br/>市场数字不可靠，我给您的是<span style={{ color: '#B07D1F' }}>知道自己不知道什么</span>。
        </Text>
        <Box style={{ flexDirection: 'column', gap: '12px', padding: '22px 26px', background: '#193B5B', borderRadius: '8px', maxWidth: '1080px' }}>
            <Text style={{ fontSize: '18px', fontWeight: 'bold', color: '#FFFFFF' }}>
                一、推翻了三条我们自己的判断，包括一条我自己上个月写的
            </Text>
            <Text style={{ fontSize: '18px', fontWeight: 'bold', color: '#FFFFFF' }}>
                二、客户真正缺的不是软件，是台架；而我们的产品定义卡在上一代材料上
            </Text>
            <Text style={{ fontSize: '18px', fontWeight: 'bold', color: '#FFFFFF' }}>
                三、「算完敢签字」这块地没人系统占 — 这是我们的位置
            </Text>
        </Box>
        <Box style={{ flexDirection: 'row', gap: '14px' }}>
            <Text style={{ fontSize: '17px', fontWeight: 'bold', color: '#242D36' }}>我需要三样东西：</Text>
            <Box style={{ flexDirection: 'column', gap: '6px', padding: '12px 16px', border: '1px solid #D5D9DF', borderRadius: '6px' }}>
                <Text style={{ fontSize: '15px', fontWeight: 'bold', color: '#B07D1F' }}>① IDC 报告原文</Text>
                <Text style={{ fontSize: '13px', color: '#5B6B7B' }}>3.64 亿目前是二手转述</Text>
            </Box>
            <Box style={{ flexDirection: 'column', gap: '6px', padding: '12px 16px', border: '1px solid #D5D9DF', borderRadius: '6px' }}>
                <Text style={{ fontSize: '15px', fontWeight: 'bold', color: '#B07D1F' }}>② 57 家里哪 6 家可以先打电话</Text>
                <Text style={{ fontSize: '13px', color: '#5B6B7B' }}>按「有没有台架」重排后确定</Text>
            </Box>
            <Box style={{ flexDirection: 'column', gap: '6px', padding: '12px 16px', border: '1px solid #D5D9DF', borderRadius: '6px' }}>
                <Text style={{ fontSize: '15px', fontWeight: 'bold', color: '#B07D1F' }}>③ 授权签一份历史项目盲测协议</Text>
                <Text style={{ fontSize: '13px', color: '#5B6B7B' }}>零额外研发成本</Text>
            </Box>
        </Box>
    </Box>

    <Box style={{ flexDirection: 'column', gap: '12px' }}>
        <Box style={{ height: '1px', background: '#E7ECF0', width: '100%' }} />
        <Text style={{ fontSize: '22px', fontWeight: 'bold', color: '#193B5B' }}>
            给我 30 天，我回来给您带一个客户签了字的结果，或者一条明确的止损结论。
        </Text>
        <Box style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
            <Text style={{ fontSize: '15px', color: '#5B6B7B' }}>刘国亮 · 产品负责人 / 前置交付工程师</Text>
            <Text style={{ fontSize: '15px', color: '#5B6B7B' }}>2026 年 10 月 29 日</Text>
        </Box>
    </Box>
</Slide>
"""

for i in sorted(P.keys()):
    fn = os.path.join(OUT, "%02d.slide" % i)
    with io.open(fn, 'w', encoding='utf-8', newline='\n') as f:
        f.write(P[i])
    print("wrote %02d.slide (%d chars)" % (i, len(P[i])))
