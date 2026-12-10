"""Produce compact EDA figures and an executed, portable narrative notebook."""
from pathlib import Path
import json
import os
os.environ.setdefault('MPLCONFIGDIR', str(Path(__file__).resolve().parents[1]/'work/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import nbformat
from nbclient import NotebookClient
from jupyter_client.kernelspec import KernelSpecManager
import sys

ROOT = Path(__file__).resolve().parents[1]


def charts():
    data = pd.read_csv(ROOT/'data/processed/quarterly.csv')
    out = ROOT/'reports/figures'
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained')
    for year, group in data.groupby('year'):
        axes[0,0].plot(group.quarter,group.domestic_revenue,marker='o',label=str(year))
    axes[0,0].set(title='Domestic IT quarterly revenue',xlabel='Quarter',ylabel='VND billion',xticks=[1,2,3,4])
    axes[0,0].legend()
    valid=data[data.domestic_yoy_pct.notna()]
    axes[0,1].bar(valid.period,valid.domestic_yoy_pct,color=['#c2523d' if x<0 else '#17847e' for x in valid.domestic_yoy_pct])
    axes[0,1].axhline(0,color='#333333',lw=.8)
    axes[0,1].tick_params(axis='x',rotation=45)
    axes[0,1].set(title='Same-quarter growth',ylabel='Year-over-year %')
    axes[1,0].plot(data.period,data.domestic_margin_pct,marker='o',color='#77519a')
    axes[1,0].tick_params(axis='x',rotation=45)
    axes[1,0].set(title='Domestic IT PBT margin',ylabel='% of revenue')
    held=data[data.baseline_forecast.notna()]
    x=range(len(held))
    axes[1,1].plot(x,held.domestic_revenue,marker='o',label='Actual')
    axes[1,1].plot(x,held.baseline_forecast,marker='s',label='Seasonal baseline')
    axes[1,1].plot(x,held.selected_forecast,marker='x',linestyle='--',label='CV-selected adjustment')
    axes[1,1].set(title='July 2025 forecast test',ylabel='VND billion',xticks=list(x),xticklabels=list(held.period))
    axes[1,1].legend(fontsize=9)
    fig.suptitle('FPT Domestic IT | dip, profitability and recovery',fontsize=18)
    fig.savefig(out/'eda.png',dpi=180)
    plt.close(fig)


def notebook():
    cells=[
      nbformat.v4.new_markdown_cell('# FPT revenue investigation\n\nRun from the repository or notebooks folder. This notebook reads the same validated outputs as the Tableau workbook. Rebuild with `python run.py` first.'),
      nbformat.v4.new_code_cell("from pathlib import Path\nimport json\nimport pandas as pd\nfrom IPython.display import display, Markdown, Image\nroot = Path.cwd()\nif not (root / 'data').exists():\n    root = root.parent\nquarterly = pd.read_csv(root / 'data/processed/quarterly.csv')\nresults = json.loads((root / 'reports/analysis.json').read_text())\ndisplay(quarterly)"),
      nbformat.v4.new_markdown_cell('## Coverage and reconciliation\nMissing values stay missing. Quarterly facts are derived only when both adjacent cumulative observations are available.'),
      nbformat.v4.new_code_cell("display(pd.read_csv(root / 'data/processed/eda_summary.csv'))\ndisplay(results['qa'])"),
      nbformat.v4.new_markdown_cell('## Exploration\nCompare the same quarter across years and examine revenue alongside PBT margin. With three years, apparent seasonality remains descriptive.'),
      nbformat.v4.new_code_cell("display(Image(filename=str(root / 'reports/figures/eda.png')))"),
      nbformat.v4.new_markdown_cell('## Questions and evidence\nAnswers are regenerated from the reconciled data. Limitations identify the additional evidence needed for a causal claim.'),
      nbformat.v4.new_code_cell("for item in results['questions']:\n    display(Markdown('### ' + item['question'] + '\\n' + item['answer'] + '\\n\\n' + item['limitation']))"),
      nbformat.v4.new_markdown_cell('## Historical forecast test\nThe July 2025 cutoff controls the training set and earlier validation outcomes. This is a retrospective case whose outcome was already known during project design.'),
      nbformat.v4.new_code_cell("display(pd.DataFrame(results['forecasts']))\ndisplay(pd.DataFrame(results['metrics']['cv_scores']))\ndisplay({k: results['metrics'][k] for k in ['baseline', 'selected', 'training_quarters', 'cv_origins']})"),
      nbformat.v4.new_markdown_cell('## Decision\nReview Q2 project acceptance milestones, cancellations and renewal rates to distinguish delivery timing from weak demand. Follow the rebound with a project-profitability review. The public data supports prioritizing that investigation, while customer-level causes require internal records.')]
    nb=nbformat.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}})
    kernel_dir=ROOT/'work/kernels/python3'
    kernel_dir.mkdir(parents=True,exist_ok=True)
    (kernel_dir/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],'display_name':'Python 3','language':'python'}))
    manager=KernelSpecManager(kernel_dirs=[str(kernel_dir.parent)])
    client=NotebookClient(nb,timeout=180,kernel_name='python3',resources={'metadata':{'path':str(ROOT)}})
    from jupyter_client import KernelManager
    client.km=KernelManager(kernel_name='python3',kernel_spec_manager=manager)
    client.execute()
    # Remove execution timing metadata so the narrative stays portable and focused.
    for cell in nb.cells:
        cell.metadata.pop('execution',None)
    (ROOT/'notebooks').mkdir(exist_ok=True)
    nbformat.write(nb,ROOT/'notebooks/FPT_analysis.ipynb')


if __name__=='__main__':
    charts()
    notebook()
