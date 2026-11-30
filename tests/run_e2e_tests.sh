#!/usr/bin/env bash
# ==============================================================================
# Master E2E Test Suite Runner
# Project: Chinese-Vietnamese Parallel Corpus 《越甸幽靈集全編》
# ==============================================================================

set -o pipefail

# ANSI color codes
BOLD="\033[1m"
GREEN="\033[0;32m"
RED="\033[0;31m"
YELLOW="\033[0;33m"
BLUE="\033[0;34m"
CYAN="\033[0;36m"
NC="\033[0m" # No Color

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

echo -e "${BOLD}${CYAN}==============================================================================${NC}"
echo -e "${BOLD}${CYAN}   E2E TEST HARNESS: Chinese-Vietnamese Parallel Corpus 《越甸幽靈集全編》   ${NC}"
echo -e "${BOLD}${CYAN}==============================================================================${NC}"
echo -e "Working Directory: ${ROOT_DIR}"
echo -e "Execution Date:    $(date -u +"%Y-%m-%dT%H:%M:%SZ")"
echo -e "Framework:         pytest with openpyxl\n"

# Check if --help was requested
if [[ "$*" == *"--help"* ]] || [[ "$*" == *"-h"* ]]; then
    echo "Usage: ./tests/run_e2e_tests.sh [OPTIONS] [PYTEST_ARGS]"
    echo ""
    echo "Options:"
    echo "  --use-example    Run tests against reference files (example/example.tsv & example.xlsx)"
    echo "  --verbose, -v    Run pytest in verbose mode"
    echo "  --tier1          Run only Tier 1 tests"
    echo "  --tier2          Run only Tier 2 tests"
    echo "  --tier3          Run only Tier 3 tests"
    echo "  --tier4          Run only Tier 4 tests"
    echo "  -h, --help       Show this help message"
    exit 0
fi

PYTEST_ARGS=()
FILTER_DESC="Full Suite (Tiers 1-4)"

for arg in "$@"; do
    case "$arg" in
        --tier1)
            PYTEST_ARGS+=("-m" "tier1")
            FILTER_DESC="Tier 1 (Feature Coverage)"
            ;;
        --tier2)
            PYTEST_ARGS+=("-m" "tier2")
            FILTER_DESC="Tier 2 (Boundary & Corner Cases)"
            ;;
        --tier3)
            PYTEST_ARGS+=("-m" "tier3")
            FILTER_DESC="Tier 3 (Cross-Feature & Parity)"
            ;;
        --tier4)
            PYTEST_ARGS+=("-m" "tier4")
            FILTER_DESC="Tier 4 (Real-World Workload Acceptance)"
            ;;
        *)
            PYTEST_ARGS+=("$arg")
            ;;
    esac
done

# Check if a specific test file or directory path was provided in arguments
HAS_PATH=false
for arg in "${PYTEST_ARGS[@]}"; do
    if [[ "$arg" == *.py ]] || [[ "$arg" == tests/* ]] || [[ -f "$arg" ]] || [[ -d "$arg" ]]; then
        HAS_PATH=true
        break
    fi
done

if [ "$HAS_PATH" = false ]; then
    PYTEST_ARGS+=("tests/")
fi

echo -e "${BLUE}▶ Target Filter:${NC} ${FILTER_DESC}"
echo -e "${BLUE}▶ Pytest Arguments:${NC} ${PYTEST_ARGS[*]:-(none)}"
echo "------------------------------------------------------------------------------"

START_TIME=$(date +%s%N)
pytest -v --tb=short -W ignore::pytest.PytestRemovedIn10Warning "${PYTEST_ARGS[@]}"
EXIT_CODE=$?
END_TIME=$(date +%s%N)
DURATION_MS=$(( (END_TIME - START_TIME) / 1000000 ))

echo "------------------------------------------------------------------------------"
echo -e "${BOLD}E2E Test Execution Summary:${NC}"
echo -e "  - Elapsed Time: ${DURATION_MS} ms"

if [ ${EXIT_CODE} -eq 0 ]; then
    echo -e "  - Status:       ${BOLD}${GREEN}PASSED (100% verification successful)${NC}"
    echo -e "${BOLD}${GREEN}==============================================================================${NC}"
    echo -e "${BOLD}${GREEN}   ALL E2E ACCEPTANCE SPECIFICATIONS COMPLIED WITH                           ${NC}"
    echo -e "${BOLD}${GREEN}==============================================================================${NC}"
else
    echo -e "  - Status:       ${BOLD}${RED}FAILED (Exit code: ${EXIT_CODE})${NC}"
    echo -e "${BOLD}${RED}==============================================================================${NC}"
    echo -e "${BOLD}${RED}   E2E ACCEPTANCE SPECIFICATIONS FAILED - INSPECT LOGS ABOVE                 ${NC}"
    echo -e "${BOLD}${RED}==============================================================================${NC}"
fi

exit ${EXIT_CODE}
