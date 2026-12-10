"""Build a portable Tableau workbook and a reproducible PDF companion."""
from pathlib import Path
import json
import os
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'work/matplotlib'))
DS = 'fpt_data'


def element(parent, tag, text=None, **attrs):
    node = ET.SubElement(parent, tag, {k.replace('_','-'): str(v) for k,v in attrs.items()})
    if text is not None:
        node.text = str(text)
    return node


def column(parent, name, datatype, role, kind):
    return element(parent,'column',name=f'[{name}]',datatype=datatype,role=role,type=kind)


def workbook(long_data, out, analysis):
    root = ET.Element('workbook', {'version':'10.5','source-platform':'mac','source-build':'10.5.0 (10500.18.0109.1050)','locale':'en_US',
                                  'xmlns:user':'http://www.tableausoftware.com/xml/user'})
    sources=element(root,'datasources')
    ds=element(sources,'datasource',name=DS,caption='FPT quarterly analysis',inline='true',version='10.5')
    connection=element(ds,'connection',**{'class':'textscan','directory':'Data','filename':'dashboard_data.csv','password':'','server':''})
    relation=element(connection,'relation',name='dashboard_data.csv',table='[dashboard_data#csv]',type='table')
    columns=element(relation,'columns',character_set='UTF-8',header='yes',locale='en_US',separator=',')
    fields=[('Period','string','dimension','nominal'),('Year','integer','dimension','nominal'),('Metric','string','dimension','nominal'),('Value','real','measure','quantitative')]
    element(ds,'aliases',enabled='yes')
    for i,(name,datatype,role,kind) in enumerate(fields):
        element(columns,'column',name=name,datatype=datatype,ordinal=i)
        column(ds,name,datatype,role,kind)
    worksheets=element(root,'worksheets')
    definitions=[('Quarterly revenue',['Domestic IT revenue'],'VND billion'),
                 ('Year over year growth',['Revenue growth'],'Percent'),
                 ('Profitability',['PBT margin'],'Percent'),
                 ('Historical forecast',['Actual','Baseline','Selected'],'VND billion')]
    for name,metrics,unit in definitions:
        sheet=element(worksheets,'worksheet',name=name)
        title=element(element(element(sheet,'layout-options'),'title'),'formatted-text')
        element(title,'run',f'{name} | {unit}',fontsize=14,bold='true')
        table=element(sheet,'table')
        view=element(table,'view')
        element(element(view,'datasources'),'datasource',name=DS,caption='FPT quarterly analysis')
        deps=element(view,'datasource-dependencies',datasource=DS)
        for fname,datatype,role,kind in fields:
            column(deps,fname,datatype,role,kind)
            derivation='Sum' if role=='measure' else 'None'
            instance=f'sum:{fname}:qk' if role=='measure' else f'none:{fname}:nk'
            element(deps,'column-instance',column=f'[{fname}]',derivation=derivation,name=f'[{instance}]',pivot='key',type=kind)
        filter_node=element(view,'filter',**{'class':'categorical','column':f'[{DS}].[none:Metric:nk]'})
        group=element(filter_node,'groupfilter',function='union')
        for metric in metrics:
            element(group,'groupfilter',function='member',level='[none:Metric:nk]',member='"'+metric+'"')
        # Each worksheet has a year selector. The dashboard exposes the revenue selector.
        filter_node=element(view,'filter',**{'class':'categorical','column':f'[{DS}].[none:Year:nk]'})
        element(filter_node,'groupfilter',function='level-members',level='[none:Year:nk]')
        slices=element(view,'slices')
        element(slices,'column',f'[{DS}].[none:Metric:nk]')
        element(slices,'column',f'[{DS}].[none:Year:nk]')
        element(view,'aggregation',value='true')
        style=element(table,'style')
        rule=element(style,'style-rule',element='axis')
        element(rule,'format',attr='title',value=unit,field=f'[{DS}].[sum:Value:qk]',scope='rows',**{'class':'0'})
        pane=element(element(table,'panes'),'pane',selection_relaxation_option='selection-relaxation-allow')
        element(element(pane,'view'),'breakdown',value='auto')
        element(pane,'mark',**{'class':'Bar' if name=='Year over year growth' else 'Line'})
        enc=element(pane,'encodings')
        element(enc,'color',column=f'[{DS}].[none:Metric:nk]')
        element(table,'rows',f'[{DS}].[sum:Value:qk]')
        element(table,'cols',f'[{DS}].[none:Period:nk]')
    dashboard=element(element(root,'dashboards'),'dashboard',name='FPT revenue investigation')
    layout=element(dashboard,'layout-options',export_orientation='landscape',export_center_horz='true',export_center_vert='true')
    element(element(element(layout,'title'),'formatted-text'),'run','FPT Domestic IT | dip and recovery',fontsize=22,bold='true')
    element(dashboard,'size',minheight=900,minwidth=1400,maxheight=900,maxwidth=1400)
    zones=element(element(dashboard,'zones'),'zone',id=0,type_v2='layout-basic',x=0,y=0,w=100000,h=100000)
    element(zones,'zone',id=1,type_v2='title',x=1000,y=1000,w=97000,h=6500)
    element(zones,'zone',id=2,type_v2='filter',name='Quarterly revenue',param=f'[{DS}].[none:Year:nk]',mode='checkdropdown',x=1000,y=9000,w=18000,h=6500)
    element(zones,'zone',id=7,type_v2='color',name='Historical forecast',param=f'[{DS}].[none:Metric:nk]',pane_specification_id=0,leg_item_layout='horz',show_title='false',x=51000,y=10000,w=47000,h=5500)
    note=element(zones,'zone',id=8,type_v2='text',x=21000,y=9000,w=28000,h=6500)
    element(element(note,'formatted-text'),'run','Year filters revenue only.\nForecasts nearly overlap; see the guide for values.',fontsize=10)
    for i,(name,metrics,unit) in enumerate(definitions):
        element(zones,'zone',id=i+3,name=name,show_title='true',x=1000+(i%2)*49000,y=17000+(i//2)*37000,w=48000,h=35000)
    footer=element(zones,'zone',id=9,type_v2='text',x=1000,y=92000,w=97000,h=6500)
    element(element(footer,'formatted-text'),'run',
            'Source: FPT original management releases, 2023-2025. PBT margin uses preliminary FY2025 PBT of VND 416bn (later revised to 440bn).\n'
            f"Historical forecast: information available 17 July 2025; only two test quarters. H1 revenue declined {abs(analysis['headline']['h1_yoy_pct']):.2f}%; Q4 supplied {analysis['headline']['q4_share_h2_increase_pct']:.1f}% of the H2 increase.",
            fontsize=10)
    # Tableau's regular worksheet interactions include tooltip inspection, selecting
    # marks, keep/exclude and worksheet year filters.
    windows=element(root,'windows',source_height=1000)
    for name,_,_ in definitions:
        window=element(windows,'window',**{'class':'worksheet','name':name})
        cards=element(window,'cards')
        left=element(element(cards,'edge',name='left'),'strip',size=160)
        for kind in ['pages','filters','marks']:
            element(left,'card',type=kind)
        top=element(cards,'edge',name='top')
        for kind in ['columns','rows','title']:
            element(element(top,'strip',size=2147483647),'card',type=kind)
        edge=element(cards,'edge',name='right')
        strip=element(edge,'strip',size=160)
        element(strip,'card',type='filter',param=f'[{DS}].[none:Year:nk]')
        element(strip,'card',type='color',param=f'[{DS}].[none:Metric:nk]',pane_specification_id=0)
        element(element(window,'viewpoint'),'zoom',type='entire-view')
    window=element(windows,'window',**{'class':'dashboard','name':'FPT revenue investigation'})
    viewpoints=element(window,'viewpoints')
    for name,_,_ in definitions:
        element(element(viewpoints,'viewpoint',name=name),'zoom',type='entire-view')
    element(window,'active',id=-1)
    element(window,'device-preview')
    ET.indent(root,space='  ')
    twb=out/'FPT_revenue.twb'
    ET.ElementTree(root).write(twb,encoding='utf-8',xml_declaration=True)
    data_dir=out/'Data'
    data_dir.mkdir(exist_ok=True)
    long_data.to_csv(data_dir/'dashboard_data.csv',index=False)
    with zipfile.ZipFile(out/'FPT_revenue.twbx','w',zipfile.ZIP_DEFLATED) as package:
        package.write(twb,twb.name)
        package.write(data_dir/'dashboard_data.csv','Data/dashboard_data.csv')


def companion(data, analysis):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig=plt.figure(figsize=(16,10),facecolor='#f5f7fa')
    fig.text(.055,.95,'FPT Domestic IT',fontsize=28,fontweight='bold',color='#142e4a')
    fig.text(.055,.915,'Revenue dip, profitability and recovery | 2023–2025',fontsize=14,color='#475569')
    h=analysis['headline']
    labels=[('H1 revenue change',f"{h['h1_change_vnd_bn']:+,.0f} bn VND"),('Q2 year-over-year',f"{h['q2_yoy_pct']:+.2f}%"),('FY2025 PBT margin',f"{h['fy_2025_margin_pct']:.2f}%"),('Q4 share of H2 gain',f"{h['q4_share_h2_increase_pct']:.1f}%")]
    for i,(label,value) in enumerate(labels):
        x=.055+i*.235
        fig.text(x,.865,label,fontsize=10,color='#64748b')
        fig.text(x,.825,value,fontsize=20,fontweight='bold',color='#142e4a')
    positions=[(.07,.48,.38,.25),(.57,.48,.38,.25),(.07,.13,.38,.25),(.57,.13,.38,.25)]
    axes=[fig.add_axes(p) for p in positions]
    colors=['#a2b8d0','#476c94','#d76b35']
    for (year,g),color in zip(data.groupby('year'),colors):
        axes[0].plot(g.quarter,g.domestic_revenue,'o-',label=str(year),color=color,lw=2)
    axes[0].set(title='Quarterly revenue',ylabel='VND billion',xticks=[1,2,3,4],xticklabels=['Q1','Q2','Q3','Q4'])
    axes[0].legend(frameon=False,ncol=3,loc='upper left')
    v=data[data.domestic_yoy_pct.notna()]
    axes[1].bar(v.period,v.domestic_yoy_pct,color=['#bd4d37' if n<0 else '#247d83' for n in v.domestic_yoy_pct])
    axes[1].axhline(0,color='#475569',lw=.7)
    axes[1].set(title='Revenue growth versus the same quarter',ylabel='%')
    axes[1].tick_params(axis='x',rotation=45)
    axes[2].plot(data.period,data.domestic_margin_pct,'o-',color='#775295',lw=2)
    axes[2].set(title='Pre-tax profit margin',ylabel='% of segment revenue')
    axes[2].tick_params(axis='x',rotation=45)
    held=data[data.baseline_forecast.notna()]
    for col,label,color,style in [('domestic_revenue','Actual','#142e4a','o-'),('baseline_forecast','Seasonal baseline','#9bacc0','s--'),('selected_forecast','Selected forecast','#d76b35','x--')]:
        axes[3].plot(held.period,held[col],style,label=label,color=color,lw=2)
    axes[3].set(title='Forecast made with the July 17 information set',ylabel='VND billion')
    axes[3].legend(frameon=False,fontsize=9)
    fig.text(.055,.045,'Source: FPT original management releases. FY2025 margin uses preliminary PBT of 416 bn VND; later annual report gives 440 bn.',fontsize=9,color='#475569')
    fig.text(.055,.025,'Portable Python-rendered companion. The interactive workbook is FPT_revenue.twbx. Forecast evaluation covers two quarters.',fontsize=9,color='#475569')
    fig.savefig(ROOT/'reports/FPT_dashboard_portable.pdf',facecolor=fig.get_facecolor())
    fig.savefig(ROOT/'reports/figures/dashboard_preview.png',dpi=150,facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    data=pd.read_csv(ROOT/'data/processed/quarterly.csv')
    analysis=json.loads((ROOT/'reports/analysis.json').read_text())
    records=[]
    for row in data.itertuples():
        for metric,col in [('Domestic IT revenue','domestic_revenue'),('Revenue growth','domestic_yoy_pct'),('PBT margin','domestic_margin_pct')]:
            val=getattr(row,col)
            if pd.notna(val):
                records.append({'Period':row.period,'Year':int(row.year),'Metric':metric,'Value':val})
        if pd.notna(row.baseline_forecast):
            for metric,col in [('Actual','domestic_revenue'),('Baseline','baseline_forecast'),('Selected','selected_forecast')]:
                records.append({'Period':row.period,'Year':int(row.year),'Metric':metric,'Value':getattr(row,col)})
    out=ROOT/'tableau'
    out.mkdir(exist_ok=True)
    (ROOT/'reports/figures').mkdir(exist_ok=True)
    workbook(pd.DataFrame(records),out,analysis)
    companion(data,analysis)
    print('Built tableau/FPT_revenue.twbx and reports/FPT_dashboard_portable.pdf. Native Tableau PDF is refreshed separately.')


if __name__=='__main__':
    main()
