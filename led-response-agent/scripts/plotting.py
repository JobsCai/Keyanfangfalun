"""Origin template first. Python is permitted only after an explicit choice."""
import hashlib
import json
import math
import sys
import webbrowser
import re
from pathlib import Path
from collections import defaultdict

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
DOWNLOAD = 'https://www.originlab.com/demodownload.aspx'

class SelectionRequired(ValueError):
    pass

def detect_origin():
    if sys.platform != 'win32':
        return None
    import winreg
    # Inspect actual installed executables, including installations with stale
    # version-independent COM registration.
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 0, winreg.KEY_READ | view) as root:
                    for index in range(winreg.QueryInfoKey(root)[0]):
                        try:
                            with winreg.OpenKey(root, winreg.EnumKey(root, index)) as key:
                                name = winreg.QueryValueEx(key, 'DisplayName')[0]
                                if not name.lower().startswith('origin'):
                                    continue
                                folder = winreg.QueryValueEx(key, 'InstallLocation')[0]
                                for exe in ('Origin64.exe', 'Origin.exe'):
                                    candidate = Path(folder) / exe
                                    if candidate.is_file():
                                        return {'name': name, 'executable': str(candidate)}
                        except OSError:
                            continue
            except OSError:
                continue
    for progid in ['Origin.Application', 'Origin.ApplicationSI']:
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid + '\\CLSID') as k:
                clsid = winreg.QueryValueEx(k, None)[0]
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, 'CLSID\\' + clsid + '\\LocalServer32') as k:
                command = winreg.QueryValueEx(k, None)[0]
            executable = command.split('"')[1] if command.startswith('"') else command.split(' /')[0]
            if Path(executable).is_file():
                return {'progid': progid, 'command': command}
        except OSError:
            continue
    # A configured executable also counts as an installation; failure to connect
    # must be reported, not silently treated as permission to use Python.
    import os, shutil
    candidate = os.environ.get('ORIGIN_EXE') or shutil.which('Origin64.exe')
    return {'executable': candidate} if candidate and Path(candidate).is_file() else None

def choose_backend(installation, choice='ask', prompt=input, interactive=None):
    if installation:
        return 'origin'
    if choice == 'ask':
        if not (sys.stdin.isatty() if interactive is None else interactive):
            raise SelectionRequired('未检测到 Origin。请先选择：下载安装 Origin，或仅用 Python 绘图。传入 --missing-origin install 或 --missing-origin python。')
        try:
            response = prompt('未检测到 Origin。1：下载安装 Origin；2：仅用 Python 绘图。请选择 [1/2]：').strip()
        except EOFError as exc:
            raise SelectionRequired('未获得绘图软件选择。请指定 --missing-origin install 或 --missing-origin python。') from exc
        choice = {'1': 'install', '2': 'python'}.get(response, 'ask')
    if choice not in ('install', 'python'):
        raise SelectionRequired('尚未作出绘图软件选择，停止绘图。')
    return choice

def specs(result):
    groups = defaultdict(list)
    for r in result['dc_valid']:
        groups[(r['device'], r['temperature_C'], r['source_type'], r['drive'], r['optical_scope'])].append(r)
    figures = []
    for name, field, ylabel in [('dc','power_mW','Optical power (mW)'),('efficiency','WPE_percent','WPE (%)')]:
        curves=[]
        for key, rows in sorted(groups.items()):
            rows=sorted(rows,key=lambda r:r['J_A_cm2'])
            curves.append({'label':f'{key[0]} ({key[1]:g} C)', 'x':[r['J_A_cm2'] for r in rows], 'y':[r[field] for r in rows]})
        if curves:
            figures.append({'name':name,'xlabel':'Current density (A/cm2)','ylabel':ylabel,'curves':curves,'reference':None})
    curves=[{'label':r['trace'], 'x':[f/1e6 for f in r['frequency_Hz']], 'y':r['relative_db']} for r in result['frequency'] if 'relative_db' in r]
    if curves:
        figures.append({'name':'frequency','xlabel':'Frequency (MHz)','ylabel':'Response (dB)','curves':curves,'reference':-10*math.log10(2)})
    return figures

def remove_origin_text_lines(svg_path):
    """Remove the spurious text decoration strokes exported by Origin 2024.

    Origin emits each affected stroke immediately after its text element. Only
    that pattern is removed; graph axes, curves and reference lines are kept.
    """
    from lxml import etree
    tree=etree.parse(str(svg_path))
    root=tree.getroot()
    svg_ns='{http://www.w3.org/2000/svg}'
    removed=0
    for node in tree.iter():
        if etree.QName(node).localname != 'text':
            continue
        line=node.getnext()
        if line is None or etree.QName(line).localname != 'path':
            continue
        path=line.get('d','')
        style=line.get('style','')
        if re.fullmatch(r'M\s*-?[\d.]+,-?[\d.]+\s+L\s*-?[\d.]+,-?[\d.]+',path) and 'stroke: black' in style and ('stroke-width: 5;' in style or 'stroke-width: 8;' in style):
            line.getparent().remove(line)
            removed+=1
    # CairoSVG does not implement Origin's mask as exported. Equivalent clipping
    # preserves the plotted area, and an explicit white page preserves the design.
    for mask in root.iter(svg_ns+'mask'):
        mask.tag=svg_ns+'clipPath'
    for group in root.iter(svg_ns+'g'):
        if 'mask' in group.attrib:
            group.set('clip-path',group.attrib.pop('mask'))
    box=re.split(r'[\s,]+',root.get('viewBox'))
    page=etree.Element(svg_ns+'rect',x='0',y='0',width=box[2],height=box[3],fill='white')
    root.insert(1,page)
    tree.write(str(svg_path),encoding='utf-8',xml_declaration=True)
    return removed

def render_origin(figures, out):
    try:
        import originpro as op
    except ImportError as e:
        raise RuntimeError('已检测到 Origin，但缺少自动化依赖。请运行 pip install originpro；不会自动改用 Python。') from e
    template=ASSETS/'bandwidth.otpu'
    if not template.is_file():
        raise FileNotFoundError('缺少随包提供的 bandwidth.otpu')
    profile=json.loads((ASSETS/'template_style.json').read_text(encoding='utf-8'))
    files=[]
    try:
        op.set_show(False)  # OriginExt.Application: separate process, never Attach.
        for spec in figures:
            g=op.new_graph(lname=spec['name'],template=str(template))
            if g is None: raise RuntimeError('Origin 未能加载提供的模板')
            layer=g[0]
            for n,c in enumerate(spec['curves']):
                w=op.new_sheet(lname=spec['name']+'_'+str(n+1))
                w.from_list(0,c['x'],lname=spec['xlabel']);w.from_list(1,c['y'],lname=c['label'])
                plot=layer.add_plot(w,1,0,type=spec.get('plot_type',202))
                plot.color=profile['colors'][n%len(profile['colors'])]
                if spec.get('plot_type',202)==202:
                    plot.symbol_kind=1
                    plot.symbol_size=profile['symbol_size']
                plot.set_cmd('-l 1')
                plot.layer.SetNumProp(plot._format_property('line.width'), profile['line_width'])
            layer.activate()
            # Template styling is retained; ranges, labels and reference values
            # are analysis data, not immutable design properties.
            op.lt_exec('layer.y.refline3.lineshow=0;layer.y.refline3.labelshow=0;')
            layer.label('XB').text='\\b('+spec['xlabel']+')'
            layer.label('YL').text='\\b('+spec['ylabel']+')'
            layer.rescale()
            if spec['reference'] is not None:
                op.lt_exec(f'layer.y.refline3.value$="{spec["reference"]}";layer.y.refline3.lineshow=1;layer.y.refline3.lineauto=0;layer.y.refline3.linestyle=2;layer.y.refline3.linecolor=1;layer.y.refline3.linethickness=2;layer.y.refline3.labelshow=0;')
                if abs(op.lt_float('layer.y.refline3.value')-spec['reference'])>1e-8:
                    raise RuntimeError('Origin 参考线未正确更新')
            if spec.get('show_legend',True):
                layer.label('Legend').text='\n'.join('\\l('+str(i+1)+') '+c['label'] for i,c in enumerate(spec['curves']))
            else:
                layer.label('Legend').remove()
            svg=out/(spec['name']+'.svg')
            g.save_fig(str(svg))
            if not svg.exists() or svg.stat().st_size == 0:
                raise RuntimeError('Origin 导出失败：'+str(svg))
            remove_origin_text_lines(svg)
            try:
                import cairosvg
            except ImportError as e:
                raise RuntimeError('Origin 2024 导出需清理文字横线。请运行 pip install cairosvg。') from e
            cairosvg.svg2png(url=str(svg),write_to=str(out/(spec['name']+'.png')),output_width=1600)
            cairosvg.svg2pdf(url=str(svg),write_to=str(out/(spec['name']+'.pdf')))
            for ext in ['png','pdf']:
                path=out/(spec['name']+'.'+ext)
                if not path.exists() or path.stat().st_size == 0:
                    raise RuntimeError('图像转换失败：'+str(path))
            files.append(spec['name']+'.png')
        project=out/'plots.opju'
        op.save(str(project))
        if not project.exists(): raise RuntimeError('Origin 工程保存失败')
    finally:
        op.exit()
    return files

def render_python(figures, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.ticker import AutoMinorLocator, MaxNLocator
    style=json.loads((ASSETS/'template_style.json').read_text(encoding='utf-8'))
    try:
        font_manager.findfont(style['font'], fallback_to_default=False)
    except ValueError as exc:
        raise RuntimeError('未找到模板所需的 Arial 字体。请安装该字体后重试，以免自动替换字体改变图形样式。') from exc
    plt.rcParams.update({'font.family':style['font'],'pdf.fonttype':42,'svg.fonttype':'none','axes.unicode_minus':False})
    files=[]
    for spec in figures:
        fig=plt.figure(figsize=style['page_inches'])
        ax=fig.add_axes(style['axes_rect'])
        for n,c in enumerate(spec['curves']):
            ax.plot(c['x'],c['y'],'-' if spec.get('plot_type')==200 else 's-',color=style['colors'][n%len(style['colors'])],linewidth=style['line_width'],markersize=style['symbol_size'],label=c['label'])
        for spine in ax.spines.values(): spine.set_linewidth(style['axis_width'])
        ax.tick_params(which='major',direction='in',length=8,width=3,labelsize=style['tick_size'],top=False,right=False)
        ax.tick_params(which='minor',direction='in',length=4,width=2)
        ax.xaxis.set_minor_locator(AutoMinorLocator(2));ax.yaxis.set_minor_locator(AutoMinorLocator(2))
        ax.xaxis.set_major_locator(MaxNLocator(6));ax.yaxis.set_major_locator(MaxNLocator(6))
        for tick in ax.get_xticklabels()+ax.get_yticklabels():tick.set_fontweight('bold')
        ax.set_xlabel(spec['xlabel'],fontsize=style['title_size'],fontweight='bold',labelpad=18)
        ax.set_ylabel(spec['ylabel'],fontsize=style['title_size'],fontweight='bold',labelpad=18)
        ax.grid(False)
        if spec.get('show_legend',True):
            ax.legend(loc='lower left',fontsize=style['legend_size'],frameon=False)
        if spec['reference'] is not None:ax.axhline(spec['reference'],color='black',linestyle='--',linewidth=2)
        for ext in ['png','pdf','svg']:fig.savefig(out/(spec['name']+'.'+ext),dpi=160)
        plt.close(fig);files.append(spec['name']+'.png')
    return files

def make_plots(result,out,missing_origin='ask'):
    installation=detect_origin()
    backend=choose_backend(installation,missing_origin)
    if backend=='install':
        webbrowser.open(DOWNLOAD)
        raise SelectionRequired('已打开 Origin 官方下载页。请完成安装与许可配置，再重新运行；本次未改用 Python。')
    figures=specs(result)
    files=render_origin(figures,out) if backend=='origin' else render_python(figures,out)
    result['plotting']={'backend':backend,'template':'bandwidth.otpu','template_sha256':hashlib.sha256((ASSETS/'bandwidth.otpu').read_bytes()).hexdigest(),'style_file':'template_style.json','missing_origin_choice':missing_origin,'reference_db':-10*math.log10(2),'note':'模板原有 -6 dB 参考线按本次计算定义替换；坐标范围按数据调整。Python 按模板参数重现样式，不直接解析 otpu。'}
    (out/'plotting.json').write_text(json.dumps(result['plotting'],ensure_ascii=False,indent=2),encoding='utf-8')
    return files
