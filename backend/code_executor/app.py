from fastapi import FastAPI
from pydantic import BaseModel, Field
import asyncio
import base64
import io
import logging
from contextlib import redirect_stdout, redirect_stderr
from typing import Any, Dict, List

app = FastAPI(title="code-executor", version="1.0.0")
logger = logging.getLogger("code_executor")
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(name)s: %(message)s')


class ExecuteRequest(BaseModel):
    code: str = Field(..., min_length=1)
    timeout_seconds: int = Field(default=8, ge=1, le=60)


class ExecuteResponse(BaseModel):
    success: bool
    output: str = ""
    error: str | None = None
    charts: List[str] = Field(default_factory=list)


FORBIDDEN_PATTERNS = [
    r'\bimport\s+os\b',
    r'\bimport\s+sys\b',
    r'\bimport\s+subprocess\b',
    r'\bos\.',
    r'\bsys\.',
    r'\bsubprocess\.',
    r'\bopen\s*\(',
    r'\bexec\s*\(',
    r'\beval\s*\(',
    r'__import__',
    r'\bimport\s+requests\b',
    r'\brequests\.',
    r'\bimport\s+urllib\b',
    r'\burllib\.',
    r'\bimport\s+socket\b',
    r'\bsocket\.',
    r'\bimport\s+shutil\b',
    r'\bshutil\.',
    r'\bimport\s+pathlib\b',
    r'\bpathlib\.',
    r'\bimport\s+pickle\b',
    r'\bpickle\.',
    r'\bimport\s+glob\b',
    r'\bglob\.',
    r'\bcompile\s*\(',
    r'\b__builtins__\b',
    r'\b__globals__\b',
    r'\b__code__\b',
]


def is_code_safe(code: str) -> bool:
    import re
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, code, re.IGNORECASE):
            logger.warning("Forbidden pattern detected: %s", pattern)
            return False
    return True


def execute_in_sandbox(code: str) -> Dict[str, Any]:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import pandas as pd
    import numpy as np
    import seaborn as sns
    import datetime
    import math
    import statistics
    import json as json_module
    import collections
    import re as re_module
    import builtins

    allowed_base_modules = [
        'pandas', 'numpy', 'matplotlib', 'seaborn',
        'datetime', 'math', 'statistics', 'json', 'collections', 're'
    ]
    original_import = builtins.__import__

    def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
        base_module = name.split('.')[0]
        if base_module in allowed_base_modules:
            return original_import(name, globals, locals, fromlist, level)
        raise ImportError(f"Import of '{name}' is not allowed in sandbox")

    exec_globals = {
        '__builtins__': {
            '__import__': safe_import,
            'print': print,
            'len': len,
            'range': range,
            'enumerate': enumerate,
            'zip': zip,
            'map': map,
            'filter': filter,
            'sorted': sorted,
            'sum': sum,
            'min': min,
            'max': max,
            'abs': abs,
            'round': round,
            'int': int,
            'float': float,
            'str': str,
            'list': list,
            'dict': dict,
            'tuple': tuple,
            'set': set,
            'bool': bool,
            'True': True,
            'False': False,
            'None': None,
            'isinstance': isinstance,
            'type': type,
            'getattr': getattr,
            'setattr': setattr,
            'hasattr': hasattr,
            'callable': callable,
            'iter': iter,
            'next': next,
            'reversed': reversed,
            'slice': slice,
            'all': all,
            'any': any,
            'chr': chr,
            'ord': ord,
            'hex': hex,
            'bin': bin,
            'oct': oct,
            'pow': pow,
            'divmod': divmod,
            'format': format,
            'repr': repr,
            'hash': hash,
            'id': id,
            'input': lambda *args: '',
            'open': None,
        },
        'pd': pd,
        'np': np,
        'plt': plt,
        'sns': sns,
        'pandas': pd,
        'numpy': np,
        'matplotlib': matplotlib,
        'datetime': datetime,
        'math': math,
        'statistics': statistics,
        'json': json_module,
        'collections': collections,
        're': re_module,
    }

    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    charts: List[str] = []

    try:
        chinese_fonts = [
            'Heiti TC', 'STHeiti', 'PingFang HK', 'Hiragino Sans GB',
            'SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans'
        ]
        plt.rcParams['font.sans-serif'] = chinese_fonts
        plt.rcParams['axes.unicode_minus'] = False
        plt.rcParams['figure.figsize'] = [12, 7]
        plt.rcParams['figure.dpi'] = 200
        plt.rcParams['font.size'] = 12
        plt.rcParams['axes.titlesize'] = 18
        plt.rcParams['axes.titleweight'] = 'bold'
        plt.rcParams['axes.labelsize'] = 14
        plt.rcParams['xtick.labelsize'] = 12
        plt.rcParams['ytick.labelsize'] = 12
        plt.rcParams['legend.fontsize'] = 12
        plt.rcParams['axes.spines.top'] = False
        plt.rcParams['axes.spines.right'] = False
        plt.rcParams['axes.grid'] = True
        plt.rcParams['grid.alpha'] = 0.3
        plt.rcParams['grid.linestyle'] = '--'

        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            exec(code, exec_globals)

        fig = plt.gcf()
        stdout_value = stdout_capture.getvalue()
        stderr_value = stderr_capture.getvalue()

        if fig.get_axes():
            buf = io.BytesIO()
            fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', facecolor='white')
            buf.seek(0)
            charts.append(base64.b64encode(buf.read()).decode('utf-8'))
            plt.close(fig)
        else:
            plt.close('all')

        return {
            'success': True,
            'output': stdout_value,
            'error': stderr_value if stderr_value else None,
            'charts': charts,
        }
    except Exception as e:
        plt.close('all')
        stdout_value = stdout_capture.getvalue()
        return {
            'success': False,
            'output': stdout_value,
            'error': str(e),
            'charts': [],
        }


@app.get('/health')
async def health() -> Dict[str, str]:
    return {'status': 'ok'}


@app.post('/execute', response_model=ExecuteResponse)
async def execute(request: ExecuteRequest) -> ExecuteResponse:
    code = request.code or ''

    try:
        compile(code, '<string>', 'exec')
    except SyntaxError as e:
        return ExecuteResponse(success=False, output='', error=str(e), charts=[])

    if not is_code_safe(code):
        return ExecuteResponse(success=False, output='', error='Code contains forbidden operations', charts=[])

    try:
        result = await asyncio.wait_for(
            asyncio.to_thread(execute_in_sandbox, code),
            timeout=request.timeout_seconds,
        )
        return ExecuteResponse(**result)
    except asyncio.TimeoutError:
        return ExecuteResponse(success=False, output='', error=f'Execution timed out after {request.timeout_seconds}s', charts=[])
    except Exception as e:
        logger.exception('Executor failed')
        return ExecuteResponse(success=False, output='', error=str(e), charts=[])
