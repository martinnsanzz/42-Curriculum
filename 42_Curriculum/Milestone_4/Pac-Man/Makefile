ONESHELL:

.DEFAULT_GOAL		:= run

# ------------------ Colors ------------------ #
RESET				:= \033[0m
BOLD				:= \033[1m
UNDERLINE			:= \033[4m
RED					:= \033[1;91m
GREEN				:= \033[1;92m
BLUE				:= \033[1;94m
YELLOW				:= \033[1;93m
PURPLE				:= \033[1;95m
CYAN				:= \033[1;96m

# ------------------ Tools  ------------------ #
OS					:= ${shell uname -s}
APP					:= ${if ${filter Darwin,${OS}},dist/Pac-Man.app,dist/pac-man}
VENV				:= .venv
UV					:= uv
RUN_COMM			:= ${UV} run python
DEBUGGER			:= pdb

# ------------------ Variables  ------------------ #
ENTRY				:= pac-man.py
CONFIG				:= config.json
SPEC				:= pac-man.spec
VERSION				:= $(shell awk -F'"' '/^version/ {print $$2; exit}' pyproject.toml)

# ------------------ Flags ------------------ #
MYPY_FLAGS			:= . --warn-return-any --warn-unused-ignores \
						--ignore-missing-imports --disallow-untyped-defs \
						--check-untyped-defs --explicit-package-bases

MYPY_STRICT_FLAGS	:= . --strict --explicit-package-bases
PYINSTALLER_FLAGS	:= --clean --noconfirm --log-level ERROR

# ------------------ Commands ------------------ #
help:
	@printf "${YELLOW}Available Commands:${RESET}"
	@printf "${CYAN}  install	->${RESET} Sync the virtual environment from uv.lock"
	@printf "${CYAN}  run		->${RESET} Run Pac-Man program"
	@printf "${CYAN}  package	->${RESET} Builds the app from '${SPEC}'"
	@printf "${CYAN}  zip		->${RESET} Zips the package '${SPEC}'"
	@printf "${CYAN}  debug		->${RESET} Run Pac-Man with pdb for debugging"
	@printf "${CYAN}  clean		->${RESET} Clean repo from unwanted files "
	@printf "${CYAN}  fclean	->${RESET} Remove caches and virtual environment"
	@printf "${CYAN}  lint		->${RESET} Run flake8 + mypy with required flags"
	@printf "${CYAN}  lint-strict	->${RESET} Run flake8 + mypy --strict"

check_uv:
	@command -v ${UV} >/dev/null 2>&1 || { \
		printf "${RED}uv not found. Install it: https://docs.astral.sh/uv/${RESET}\n"; \
		exit 1; \
	}

install: check_uv
	@if ! ${UV} sync --check >/dev/null 2>&1; then \
		printf "${YELLOW}Installing dependencies...${RESET}\n"; \
		${UV} sync >/dev/null 2>&1 || exit 1; \
	fi
	@printf "${GREEN}Everything installed${RESET}\n"

run: install
	@printf "${GREEN}\nRunning program... !!${RESET}\n"
	@${RUN_COMM} ${ENTRY} ${CONFIG}

package:
	@test -f ${SPEC} || { \
		printf "${RED}\nError: '${SPEC}' not found in the project root.${RESET}\n" >&2; \
		exit 1; \
	}
	@printf "${GREEN}\nBuilding the app... !!${RESET}\n"
	@${UV} sync --group build --quiet
	@rm -rf build dist
	@${UV} run --group build pyinstaller ${PYINSTALLER_FLAGS} ${SPEC}
	@printf "${GREEN}\nDone! Find it in dist/${RESET}\n"

zip:
	@case "${OS}" in \
		(MINGW*|MSYS*|CYGWIN*) \
			printf "${RED}\nWindows is not supported by 'make zip'. Use the GitHub Actions build instead.${RESET}\n" >&2; \
			exit 1 ;; \
	esac
	@[ -e "${APP}" ] || ${MAKE} --no-print-directory package
	@printf "${GREEN}\nZipping the app... !!${RESET}\n"
	@if [ "${OS}" = "Darwin" ]; then \
		ditto -c -k --keepParent dist/Pac-Man.app pac-man-${VERSION}-macos.zip; \
		printf "${GREEN}\nDone! Created pac-man-${VERSION}-macos.zip${RESET}\n"; \
	else \
		cd dist && zip -q -r ../pac-man-${VERSION}-linux.zip pac-man -x "*.DS_Store"; \
		printf "${GREEN}\nDone! Created pac-man-${VERSION}-linux.zip${RESET}\n"; \
	fi

debug: install
	@printf "${GREEN}\nRunning program in debug mode... !!${RESET}\n"
	@${RUN_COMM} -m ${DEBUGGER} ${ENTRY} ${CONFIG}

clean:
	@printf "${RED}Removing '.mypy_cache' folders.${RESET}\n"
	@find . -type d -name .mypy_cache -exec rm -rf {} +

	@printf "${RED}Removing '.ruff_cache' folders.${RESET}\n"
	@find . -type d -name .ruff_cache -exec rm -rf {} +

	@printf "${RED}Removing '__pycache__' folders.${RESET}\n"
	@find . -type d -name __pycache__ -exec rm -rf {} +

	@printf "${RED}Removing '.pytest_cache' folders.${RESET}\n"
	@find . -type d -name .pytest_cache -exec rm -rf {} +

	@printf "${RED}Removing '.pyc' files.${RESET}\n"
	@find . -type f -name "*.pyc" -exec rm -rf {} +

	@printf "${RED}Removing 'data' folder and its contents.${RESET}\n"
	@rm -rf data

	@printf "${RED}Removing 'dist' folder.${RESET}\n"
	@rm -rf dist

	@printf "${RED}Removing 'build' folder.${RESET}\n"
	@rm -rf build

	@printf "${RED}Removing '.zip' folder.${RESET}\n"
	@rm -rf *.zip



fclean: clean
	@printf "${RED}Removing '.venv'.${RESET}\n"
	@rm -rf ${VENV}

	@printf "${YELLOW}\nMAKE SURE YOU EXIT VENV 'deactivate'.${RESET}\n"

lint:
	@printf "${YELLOW}Running flake8...${RESET}\n"
	-@${UV} run flake8 . && printf "${GREEN}✓ flake8 passed${RESET}\n" || true

	@printf "${YELLOW}\nRunning mypy...${RESET}\n"
	-@${UV} run mypy ${MYPY_FLAGS} && printf "${GREEN}✓ mypy passed${RESET}\n" || true

lint-strict:
	@printf "${YELLOW}Running flake8...${RESET}\n"
	-@${UV} run flake8 . && printf "${GREEN}✓ flake8 passed${RESET}\n" || true

	@printf "${YELLOW}\nRunning mypy --strict...${RESET}\n"
	-@${UV} run mypy ${MYPY_STRICT_FLAGS} && printf "${GREEN}✓ mypy --strict passed${RESET}\n"|| true

.PHONY: help install run package zip debug clean fclean lint lint-strict