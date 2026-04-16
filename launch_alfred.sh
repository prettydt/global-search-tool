#!/bin/bash
# Alfred 风格搜索启动器
# 运行: bash launch_alfred.sh

EXPAT_LIB="$(brew --prefix expat)/lib"
PYTHON="/opt/homebrew/bin/python3.14"
SCRIPT="$(dirname "$0")/alfred_search.py"

exec DYLD_LIBRARY_PATH="$EXPAT_LIB" "$PYTHON" "$SCRIPT"
