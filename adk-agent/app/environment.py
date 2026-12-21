"""Середовище агента: перевірені відомості про команди Git.

Детермінований код без LLM. Джерела фактів:
- S. Chacon, B. Straub. "Pro Git", 2nd ed. (Apress, 2014), https://git-scm.com/book
- Офіційна довідка Git: https://git-scm.com/docs/<команда>
  (git-init, git-clone, git-commit, git-branch, git-merge, git-rebase,
   git-revert, git-reset, git-cherry-pick)

Критерій для rewrites_history (прийнятий у цій роботі): команда «переписує
історію», якщо після її виконання наявні коміти замінюються новими або
перестають бути досяжними з поточної гілки.
"""

GIT_COMMANDS: dict[str, str] = {
    "init": (
        "git init створює новий порожній репозиторій Git у поточному каталозі: "
        "створюється службовий підкаталог .git. Використовується, щоб почати "
        "відстеження версій проєкту, який ще не є репозиторієм."
    ),
    "clone": (
        "git clone копіює наявний репозиторій разом із повною історією в новий "
        "каталог. У копії налаштовується посилання origin на вихідний "
        "репозиторій, а також гілки відстеження віддалених гілок."
    ),
    "commit": (
        "git commit записує зміни, додані до індексу (staging area), як новий "
        "коміт: знімок проєкту з повідомленням і посиланням на батьківський "
        "коміт. Кожен коміт має унікальний SHA-хеш."
    ),
    "branch": (
        "git branch створює, показує, перейменовує і видаляє гілки. Гілка є "
        "легким рухомим вказівником на коміт; саме створення гілки не "
        "перемикає на неї."
    ),
    "merge": (
        "git merge об'єднує зміни іншої гілки в поточну. Якщо історії розійшлися, "
        "створюється коміт злиття з двома батьками; якщо поточна гілка є "
        "предком, відбувається fast-forward без нового коміту."
    ),
    "rebase": (
        "git rebase переносить коміти поточної гілки поверх іншої бази, "
        "створюючи нові коміти з новими хешами. Історія стає лінійною, але "
        "переписується, тому не слід перебазовувати коміти, які вже "
        "опубліковано для інших."
    ),
    "revert": (
        "git revert створює новий коміт, який скасовує зміни зазначеного коміту. "
        "Наявна історія не змінюється, тому команда безпечна для "
        "опублікованих гілок."
    ),
    "reset": (
        "git reset переміщує поточну гілку на вказаний коміт. Режими --soft, "
        "--mixed (за замовчуванням) і --hard визначають, чи змінюються індекс "
        "і робоче дерево; --hard відкидає незафіксовані зміни."
    ),
    "cherry-pick": (
        "git cherry-pick застосовує зміни одного чи кількох вказаних комітів "
        "поверх поточної гілки, створюючи нові коміти з іншими хешами. Дозволяє "
        "перенести окремий коміт без злиття всієї гілки."
    ),
}

# команда -> (чи переписує історію, пояснення)
REWRITES: dict[str, tuple[bool, str]] = {
    "init": (False, "створює новий репозиторій і не змінює жодних комітів."),
    "clone": (False, "копіює наявну історію без змін."),
    "commit": (
        False,
        "додає новий коміт поверх поточного; виняток: з прапорцем "
        "--amend останній коміт замінюється новим.",
    ),
    "branch": (
        False,
        "створює, перейменовує чи видаляє вказівник на коміт; самі "
        "коміти не змінюються.",
    ),
    "merge": (
        False,
        "додає коміт злиття або пересуває вказівник уперед; наявні "
        "коміти лишаються без змін.",
    ),
    "rebase": (True, "створює нові коміти замість наявних, тому їхні хеші змінюються."),
    "revert": (
        False,
        "додає новий коміт, що скасовує зміни; старі коміти лишаються в історії.",
    ),
    "reset": (
        True,
        "переміщує вказівник гілки на інший коміт; коміти, на які "
        "гілка вказувала раніше, перестають бути досяжними з неї.",
    ),
    "cherry-pick": (
        False,
        "створює нові коміти на поточній гілці; початкові коміти залишаються на місці.",
    ),
}

NOT_FOUND = "NOT_FOUND"


def normalize_name(name: str) -> str:
    """Зводить 'Git Cherry Pick', 'cherry_pick', ' CHERRY-PICK ' до ключа 'cherry-pick'."""
    key = name.strip().lower().replace("_", "-").replace(" ", "-")
    if key.startswith("git-"):
        key = key[len("git-") :]
    return key


def lookup_git_command(name: str) -> str:
    """Return verified information about one Git command.

    Use it when the user asks about a specific Git command such as init,
    clone, commit, branch, merge, rebase, revert, reset or cherry-pick.

    Args:
        name: identifier of the command, for example "rebase" or "cherry-pick".

    Returns:
        "<id>: <description>" or a line starting with NOT_FOUND.
    """
    key = normalize_name(name)
    if key not in GIT_COMMANDS:
        return f"{NOT_FOUND}: no verified information about '{name}'."
    return f"{key}: {GIT_COMMANDS[key]}"


def rewrites_history(command: str) -> str:
    """Tell whether a Git command rewrites existing commit history.

    Use it when the user asks whether a command is safe for shared branches
    or whether it changes already existing commits. Supported commands:
    init, clone, commit, branch, merge, rebase, revert, reset, cherry-pick.

    Args:
        command: identifier of the command, for example "reset".

    Returns:
        "<id>: rewrites_history=YES|NO. <explanation>" or a line starting
        with NOT_FOUND.
    """
    key = normalize_name(command)
    if key not in REWRITES:
        return f"{NOT_FOUND}: no verified information about '{command}'."
    flag, reason = REWRITES[key]
    return f"{key}: rewrites_history={'YES' if flag else 'NO'}. {reason}"
