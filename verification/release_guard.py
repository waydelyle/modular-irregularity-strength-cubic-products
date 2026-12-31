#!/usr/bin/env python3
"""
Pure-stdlib runtime guards, strict POSIX path resolution, non-blocking regular
file I/O, strict JSON / ORCID / PNG validation, repository inventory scanning,
and atomic dir_fd publication helpers.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import decimal
import hashlib
import io
import json
import math
import os
import pathlib
import re
import secrets
import stat
import struct
import unicodedata
import zlib
from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Sequence, Set, Tuple


RELEASE_VERSION = "v1.0.1"
CANONICAL_ORCID = "0009-0002-3379-4540"
CANONICAL_CREATOR_NAME = "Lyle, Wayde"

CANONICAL_FIGURE_REL = "figures/diagnostic.png"
CANONICAL_FIGURE_SHA256 = (
    "0954d7e1307831d488911bda44f9aebefc7913230454190cd84830582d3d015d"
)

IMMUTABLE_RELEASE_SHA256: Mapping[str, str] = {
    ".gitignore": "54c4a2df8b76ea0658b3a3d73390b2b3aab414a32f56aa84cc7eddf5850e8282",
    "LICENSE": "87139eeaa93ec7b45b301588027b7eac36bbdf2a43389ce15e93724649624c5b",
    "README.md": "3d16039801708ad31e723fcc8b3b5d195a5be06d345b728ae990986ae770341d",
    "data/dead_end_ledger.csv": "5dfd1f208ab96d18f1e1ce22e20bc87708659579c5079e4837f4f0da26295a58",
    "figures/diagnostic.png": CANONICAL_FIGURE_SHA256,
    "paper/PRIOR_ART.md": "1904fda629cd25d66b07e2d99f3344043a4d20ac0d7afbd19786a2dab5cec4ac",
    "paper/PROOF.md": "5f5718ea9d1af61fc41037dd22a30e58c31fe95040a1ce1536da2c45d0932bbc",
    "witnesses/C100_GP_5_2.txt": "652f208da830d4057e757d9831c6b2078ea41ea06664c3674a304b5935b77553",
    "witnesses/C101_GP_12_5.txt": "85a7353ff30923abb5946377d57e48e9fbc3768b4afcedf9307bc0aa320a58f3",
    "witnesses/C10_GP_5_2.txt": "710c715230e69468acbf1373966289c75f0cacdfb1e6d30c15882c12cc97c525",
    "witnesses/C11_GP_12_5.txt": "90c3fbbf48c8098c8e2c158e4f7400f09296dc5fc6b578d12536f2eb7b13da6b",
    "witnesses/C12_GP_5_2.txt": "293def5f38a621f748d8910cfa5d8dfdce0dc50de7a201706ac52064fb291cef",
    "witnesses/C13_K_4_0.txt": "f180b05900e571c41172a7330c538789508376851869be1e5e50b4eb482975d0",
    "witnesses/C14_GP_5_2.txt": "fba51cd4fb277346c53f104d0a6b8728346339ca8871e175dd6cec916254632a",
    "witnesses/C16_GP_5_2.txt": "5819e1f353206d99032aa679690f06ab4b45f43975f5c6583046ab60a4478492",
    "witnesses/C18_GP_5_2.txt": "a1428c8140db27e8a4492c945f99193f1984b6aff6be5518e7234203a153774e",
    "witnesses/C18_K_8_0.txt": "1357969e2d8c0055bc6f07cd5ba8f311765cc9a61b59974c9bdb270b661fc4f1",
    "witnesses/C20_GP_5_2.txt": "4bc873aa40204713ede72e0278d49f7fedf4c4bee2d1154268fbea3fd63171a7",
    "witnesses/C22_GP_5_2.txt": "0ae6703fdd6723471a59c22133e1584697cf24fe1c65eb4fb7976a1556c5f935",
    "witnesses/C24_GP_5_2.txt": "baf46abb7a2667527b51571d5964e1e76aa6f8fee2f8249fe34317095efe85d1",
    "witnesses/C26_GP_5_2.txt": "3804dd53e7ba580a6d90754e59d9e8f6759a265e38ebf1bf095289b44289eac5",
    "witnesses/C28_GP_5_2.txt": "fd0a78903679231cbebbd0b97543037b0e71730e00202baa0883c85fa6ce2439",
    "witnesses/C29_K_8_0.txt": "27e6a4dd3c39f1b8b2a4fd317a1110fa2a30d5f8e3016ca9fd11df1dd2d3a955",
    "witnesses/C30_GP_5_2.txt": "ffa86a84fc918dc9b840c38d9433b6185999ed391de5ba6697d9eff3b1b674e2",
    "witnesses/C32_GP_5_2.txt": "1114023910e8a620b59efd5f9a4b41854df161d244162896f6946586446a38d0",
    "witnesses/C42_FANO_7_3.txt": "e00faf7b36326a58084e8512dfb97d0d4496ce7450f5b0346598322dc9443bc1",
    "witnesses/C4_BIP_2_0.txt": "248e5830c718fe9dfce3cfeccf108ed357f7be19eeeb65d1a71963fdfafa4107",
    "witnesses/C4_BIP_4_0.txt": "27bbddb40d4413878bc672bc5111bc13f8ccd33a0325c701017be87498111420",
    "witnesses/C4_BIP_5_0.txt": "e5c0b8c0d4530a5cd21f04d5e7293c847a08b893cf96b8515fce850933ebdd82",
    "witnesses/C4_FANO_7_3.txt": "055fd5d8d7788496ed49d1cd736765bc7272b9d9c022f70ef1d25933d5d78ee7",
    "witnesses/C4_GP_5_2.txt": "249f9efda97aa8e846209e7925fc228d280b8d8ed43bee1413186f1bd6805700",
    "witnesses/C4_K_2_0.txt": "ca671f5270b6809f7b304714885bc33ae34982e3bad15f842b48a9338b14f747",
    "witnesses/C4_K_3_0.txt": "e8ef9aebfe52dc6eff2d682a5f21903a534dd3744ecd77128fdd7570b50e8966",
    "witnesses/C5_GP_10_2.txt": "fabf80cdf6e4461d1c81dfc644fc41f5a2866e6a63b421074cdc5562b5298362",
    "witnesses/C5_GP_8_3.txt": "c46bb1e49eca3b1dc5bb9369bd60a2604fbcc6941c6eea1d07e748f2fa0bbae6",
    "witnesses/C5_K_2_0.txt": "328f1cf74456e86fdc1a346e39a2fef061976ef790cf1b3b50a2b432b423cbb5",
    "witnesses/C64_K_16_0.txt": "b442decbb76027fa7a3c8f56359fc398966cdbd0762c4c6569ac7226e3d2d18d",
    "witnesses/C65_K_16_0.txt": "f091e67face75651e1b43d214536bd090dfc4348eb1588e311f4e81f550db4c0",
    "witnesses/C6_FANO_7_3.txt": "90de097f40a91b38ee857eda3dc3b5941e3c176c268c01954c5d274b3f5febf5",
    "witnesses/C6_GP_5_2.txt": "1333689a087dd748ff1bb386ec53612bbe3c68ff25d8cfd1905263fe23485e60",
    "witnesses/C6_K_2_0.txt": "851948f4769f8faceed613e55a7f0c256b18d1570342b520c3ccf9517a056a1c",
    "witnesses/C7_BIP_4_0.txt": "b024584c4dbe41a6251d4e528dd6dfca89da6f7d43ffc58aa30667b536f7d8e8",
    "witnesses/C7_GP_8_3.txt": "4700f2434a6dc81abea8b7d6b1e804cbe8c5b0eb2ec3c2b0855b0a7c3e935198",
    "witnesses/C7_K_2_0.txt": "157b21d8cd0c5c3d794e43d80e29ba904e371ac437df46d916de7282bc005558",
    "witnesses/C8_GP_5_2.txt": "2093b19476090ed0819bdb75da96d9326c55b92dd7baf2d061f9b77a8fb256cf",
    "witnesses/C8_K_4_0.txt": "050f9030aaf9295bebfd9a47fc2053cd54efa2dea87574ac36b620e083084481",
    "witnesses/C9_BIP_4_0.txt": "26286def2c00f4caf1ccf6e0c0023efd2713be624f3dd8e00dfdb9e4acb8ea79",
    "witnesses/C9_GP_10_2.txt": "c09a64dd590bc49353d2371e02d21da2578d6408c84e3fede3845535dfa398f2",
}

EXPECTED_TRACKED_FILES: FrozenSet[str] = frozenset(
    set(IMMUTABLE_RELEASE_SHA256.keys())
    | {
        ".zenodo.json",
        "figures/generate_figure.py",
        "verification/release_guard.py",
        "verification/verify_all.py",
    }
)

# Compiled fullmatch-only regex patterns (all anchored with \A...\Z).
_STRICT_TEXT_NO_TAB_RE = re.compile(
    r"\A[^\x00-\x09\x0b-\x1f\x7f-\x9f\u2028\u2029\ufeff\ud800-\udfff]*\Z"
)
_STRICT_TEXT_WITH_TAB_RE = re.compile(
    r"\A[^\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029\ufeff\ud800-\udfff]*\Z"
)
_STRICT_SINGLE_LINE_STR_RE = re.compile(
    r"\A[^\x00-\x1f\x7f-\x9f\u2028\u2029\ufeff\ud800-\udfff]*\Z"
)
_JSON_INT_RE = re.compile(r"\A-?(?:0|[1-9][0-9]*)\Z")
_ORCID_RE = re.compile(r"\A[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]\Z")
_SEMVER_TAG_RE = re.compile(r"\Av[0-9]+\.[0-9]+\.[0-9]+\Z")
_DOI_RE = re.compile(r"\A10\.[0-9]{4,9}/[^\s]+\Z")
_ARXIV_RE = re.compile(r"\AarXiv:[0-9]{4}\.[0-9]{4,5}(?:v[1-9][0-9]*)?\Z")
_SHA256_LINE_RE = re.compile(r"\A([0-9a-f]{64})  ([^\x00-\x1f\x7f]+)\Z")
_PNG_CHUNK_TYPE_RE = re.compile(r"\A[A-Za-z]{4}\Z")
_HEX40_RE = re.compile(r"\A[0-9a-f]{40}\Z")
_HEX2_RE = re.compile(r"\A[0-9a-f]{2}\Z")
_HEX38_RE = re.compile(r"\A[0-9a-f]{38}\Z")
_GIT_PACK_FILE_RE = re.compile(
    r"\A(?:pack-[0-9a-f]{40}\.(?:pack|idx|rev|bitmap|mtimes)|multi-pack-index)\Z"
)
_GIT_COMMIT_GRAPH_FILE_RE = re.compile(
    r"\A(?:commit-graph-chain|graph-[0-9a-f]{40}\.graph)\Z"
)
_GIT_CORE_HEADER_RE = re.compile(r"\A[ \t]*\[core\][ \t]*\Z")
_GIT_REF_ASCII_RE = re.compile(r"\A[\x21-\x7e]+\Z")
_GIT_PACKED_REF_LINE_RE = re.compile(r"\A([0-9a-f]{40}) ([\x21-\x7e]+)\Z")
_GIT_PEELED_LINE_RE = re.compile(r"\A\^[0-9a-f]{40}\Z")

_PNG_SIG = b"\x89PNG\r\n\x1a\n"
_PNG_ALLOWED_BIT_DEPTHS: Mapping[int, Tuple[FrozenSet[int], int]] = {
    0: (frozenset({1, 2, 4, 8, 16}), 1),
    2: (frozenset({8, 16}), 3),
    3: (frozenset({1, 2, 4, 8}), 1),
    4: (frozenset({8, 16}), 2),
    6: (frozenset({8, 16}), 4),
}
_ADAM7_PASSES: Tuple[Tuple[int, int, int, int], ...] = (
    (0, 0, 8, 8),
    (4, 0, 8, 8),
    (0, 4, 4, 8),
    (2, 0, 4, 4),
    (0, 2, 2, 4),
    (1, 0, 2, 2),
    (0, 1, 1, 2),
)

_ALLOWED_GIT_TOP_LEVEL_FILES: FrozenSet[str] = frozenset(
    {
        "HEAD",
        "config",
        "description",
        "index",
        "packed-refs",
        "COMMIT_EDITMSG",
        "FETCH_HEAD",
        "ORIG_HEAD",
        "MERGE_HEAD",
        "MERGE_MODE",
        "MERGE_MSG",
        "AUTO_MERGE",
        "shallow",
    }
)
_ALLOWED_GIT_TOP_LEVEL_DIRS: FrozenSet[str] = frozenset(
    {
        "branches",
        "hooks",
        "info",
        "logs",
        "objects",
        "refs",
    }
)
_ALLOWED_GIT_OBJECTS_INFO_FILES: FrozenSet[str] = frozenset(
    {"packs", "alternates", "http-alternates", "commit-graph"}
)
_ALLOWED_GIT_INFO_FILES: FrozenSet[str] = frozenset(
    {"exclude", "attributes", "refs", "grafts"}
)

_ZENODO_ROOT_KEYS: FrozenSet[str] = frozenset(
    {
        "title",
        "upload_type",
        "version",
        "license",
        "creators",
        "description",
        "keywords",
        "related_identifiers",
    }
)
_ZENODO_CREATOR_KEYS: FrozenSet[str] = frozenset({"name", "affiliation", "orcid"})
_ZENODO_RELATED_KEYS: FrozenSet[str] = frozenset({"identifier", "relation", "scheme"})
_ZENODO_RELATIONS: FrozenSet[str] = frozenset(
    {"cites", "isSupplementTo", "isDerivedFrom", "isDocumentedBy"}
)
_ZENODO_SCHEMES: FrozenSet[str] = frozenset({"doi", "arxiv", "url"})


# ---------------------------------------------------------------------------
# Always-On Runtime Guards
# ---------------------------------------------------------------------------


def require(cond: bool, msg: str) -> None:
    """Always-on runtime invariant check raising ValueError."""
    if not cond:
        raise ValueError(msg)


def safe_int_repr(value: int) -> str:
    """Render an integer safely without huge-integer string conversion DoS."""
    if type(value) is not int:
        return repr(type(value).__name__)
    if value.bit_length() > 256:
        return f"<int bit_length={value.bit_length()}>"
    return str(value)


def require_int(value: object, name: str = "value") -> int:
    """Require an exact Python int (strictly rejecting bool and non-int types)."""
    if type(value) is not int:
        raise ValueError(f"{name} must be an exact int, got {type(value).__name__}")
    return value


def require_bool(value: object, name: str = "value") -> bool:
    """Require an exact Python bool."""
    if type(value) is not bool:
        raise ValueError(f"{name} must be an exact bool, got {type(value).__name__}")
    return value


def require_str(value: object, name: str = "value") -> str:
    """Require an exact Python str."""
    if type(value) is not str:
        raise ValueError(f"{name} must be an exact str, got {type(value).__name__}")
    return value


def python_subprocess_cmd(args: Sequence[str]) -> List[str]:
    """Build a Python subprocess argv propagating -B and -O/-OO flags."""
    cmd: List[str] = [sys.executable, "-B"]
    if sys.flags.optimize >= 2:
        cmd.append("-OO")
    elif sys.flags.optimize == 1:
        cmd.append("-O")
    for item in args:
        require_str(item, "subprocess arg")
        cmd.append(item)
    return cmd


# ---------------------------------------------------------------------------
# Strict UTF-8 LF-Only Text Decoding (Zero .splitlines())
# ---------------------------------------------------------------------------


def decode_utf8_lf_strict(
    raw: bytes,
    label: str = "file",
    *,
    allow_tab: bool = False,
    require_trailing_lf: bool = False,
) -> str:
    """Decode raw bytes as strict UTF-8 LF-only text without BOM or control chars."""
    if type(raw) is not bytes:
        raise ValueError(f"{label}: expected bytes, got {type(raw).__name__}")
    require_bool(allow_tab, "allow_tab")
    require_bool(require_trailing_lf, "require_trailing_lf")
    if raw.startswith(b"\xef\xbb\xbf") or raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        raise ValueError(f"{label}: BOM is forbidden")
    if b"\x00" in raw:
        raise ValueError(f"{label}: NUL byte is forbidden")
    if b"\r" in raw:
        raise ValueError(f"{label}: CR byte is forbidden (LF-only required)")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{label}: invalid UTF-8 encoding") from exc
    pattern = _STRICT_TEXT_WITH_TAB_RE if allow_tab else _STRICT_TEXT_NO_TAB_RE
    if pattern.fullmatch(text) is None:
        raise ValueError(
            f"{label}: forbidden control character, Unicode line break, or surrogate"
        )
    if require_trailing_lf and (not text or not text.endswith("\n")):
        raise ValueError(f"{label}: must end with LF")
    return text


def split_lf_lines(text: str, *, require_trailing_lf: bool = True) -> List[str]:
    """Split LF-only text without using str.splitlines()."""
    require_str(text, "text")
    require_bool(require_trailing_lf, "require_trailing_lf")
    if "\r" in text:
        raise ValueError("CR character is forbidden (LF-only required)")
    if _STRICT_TEXT_WITH_TAB_RE.fullmatch(text) is None:
        raise ValueError("Forbidden control character or Unicode line break in text")
    if text == "":
        if require_trailing_lf:
            raise ValueError("Empty text missing required trailing LF")
        return []
    if text.endswith("\n"):
        return text[:-1].split("\n")
    if require_trailing_lf:
        raise ValueError("Text must end with trailing LF")
    return text.split("\n")


# ---------------------------------------------------------------------------
# Strict Raw-Component POSIX Path Resolver & Non-Blocking Regular-File I/O
# ---------------------------------------------------------------------------


def _expand_macos_leading_os_symlink(
    parts: List[str], allow_leading_os_symlinks: bool
) -> List[str]:
    """Allow only leading macOS /tmp, /var, /etc OS symlinks when not followed by '..'."""
    if not allow_leading_os_symlinks or sys.platform != "darwin":
        return parts
    if len(parts) < 2 or parts[0] != "":
        return parts
    head = parts[1]
    if head not in ("tmp", "var", "etc"):
        return parts
    if len(parts) >= 3 and parts[2] == "..":
        # Reject sym/../ such as /tmp/../etc
        return parts
    link_path = "/" + head
    try:
        st = os.lstat(link_path)
    except OSError:
        return parts
    if not stat.S_ISLNK(st.st_mode):
        return parts
    try:
        target = os.readlink(link_path)
    except OSError:
        return parts
    if target == f"private/{head}" or target == f"/private/{head}":
        return ["", "private", head] + parts[2:]
    return parts


def _lstat_or_none(path_str: str) -> Optional[os.stat_result]:
    try:
        return os.lstat(path_str)
    except FileNotFoundError:
        return None
    except NotADirectoryError as exc:
        raise ValueError(f"Non-directory traversal rejected: {path_str}") from exc
    except OSError as exc:
        raise ValueError(f"Cannot inspect path {path_str}: {exc}") from exc


def _validate_existing_base_dir(
    base_dir: pathlib.Path, allow_leading_os_symlinks: bool
) -> List[str]:
    raw_base = str(base_dir)
    if not raw_base.startswith("/"):
        raise ValueError("base_dir must be an absolute path")
    parts = _expand_macos_leading_os_symlink(raw_base.split("/"), allow_leading_os_symlinks)
    acc: List[str] = []
    for idx, comp in enumerate(parts):
        if idx == 0:
            continue
        if comp == "":
            continue
        if comp in (".", ".."):
            raise ValueError(f"Non-canonical base_dir component: {raw_base}")
        acc.append(comp)
        cur = "/" + "/".join(acc)
        st = _lstat_or_none(cur)
        if st is None:
            raise ValueError(f"Missing base_dir component: {cur}")
        if stat.S_ISLNK(st.st_mode):
            raise ValueError(f"Symlink component rejected in base_dir: {cur}")
        if not stat.S_ISDIR(st.st_mode):
            raise ValueError(f"Non-directory component in base_dir: {cur}")
    return acc


def resolve_posix_path_strict(
    raw_path: str,
    *,
    expect: str,
    base_dir: Optional[pathlib.Path] = None,
    allow_leading_os_symlinks: bool = True,
    allow_missing_parents: bool = False,
) -> pathlib.Path:
    """
    Walk raw POSIX path components before constructing Path(...).
    Rejects trailing '/' and '/.' on file paths, symlinks (except leading
    macOS /tmp, /var, /etc OS symlinks), sym/../, file/../, file/., file/,
    and unexpected file types.
    """
    require_str(raw_path, "raw_path")
    require_bool(allow_leading_os_symlinks, "allow_leading_os_symlinks")
    require_bool(allow_missing_parents, "allow_missing_parents")
    if expect not in ("regular_file", "directory", "output_file"):
        raise ValueError(f"Unsupported expect mode: {expect!r}")
    if not raw_path:
        raise ValueError("Path must be non-empty")
    if "\x00" in raw_path or _STRICT_SINGLE_LINE_STR_RE.fullmatch(raw_path) is None:
        raise ValueError("Path contains forbidden control character or NUL")

    raw_parts = raw_path.split("/")
    if expect in ("regular_file", "output_file"):
        if raw_path.endswith("/"):
            raise ValueError(f"File path must not end with '/': {raw_path!r}")
        if raw_parts[-1] in ("", ".", ".."):
            raise ValueError(f"File path must not end with {raw_parts[-1]!r}: {raw_path!r}")

    if raw_path.startswith("/"):
        walk_parts = _expand_macos_leading_os_symlink(raw_parts, allow_leading_os_symlinks)
        acc: List[str] = []
        start_idx = 1
    else:
        resolved_base = pathlib.Path(os.getcwd()) if base_dir is None else base_dir
        acc = _validate_existing_base_dir(resolved_base, allow_leading_os_symlinks)
        walk_parts = raw_parts
        start_idx = 0

    missing_depth = 0
    for idx in range(start_idx, len(walk_parts)):
        comp = walk_parts[idx]
        is_last = idx == len(walk_parts) - 1
        cur_str = "/" if not acc else "/" + "/".join(acc)

        if comp == "":
            # Consecutive slash or trailing slash on directory path.
            if missing_depth == 0:
                st = _lstat_or_none(cur_str)
                if st is None or stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                    raise ValueError(f"Non-directory slash traversal rejected: {raw_path!r}")
            continue

        if comp == ".":
            if missing_depth > 0:
                raise ValueError(f"Dot component after missing path rejected: {raw_path!r}")
            st = _lstat_or_none(cur_str)
            if st is None:
                raise ValueError(f"Missing directory before '.': {raw_path!r}")
            if stat.S_ISLNK(st.st_mode):
                raise ValueError(f"Symlink traversal before '.' rejected: {raw_path!r}")
            if not stat.S_ISDIR(st.st_mode):
                raise ValueError(f"Non-directory traversal before '.' rejected: {raw_path!r}")
            continue

        if comp == "..":
            if missing_depth > 0:
                raise ValueError(f"Parent '..' after missing path rejected: {raw_path!r}")
            st = _lstat_or_none(cur_str)
            if st is None:
                raise ValueError(f"Missing directory before '..': {raw_path!r}")
            if stat.S_ISLNK(st.st_mode):
                raise ValueError(f"Symlink traversal before '..' rejected: {raw_path!r}")
            if not stat.S_ISDIR(st.st_mode):
                raise ValueError(f"Non-directory traversal before '..' rejected: {raw_path!r}")
            if acc:
                acc.pop()
            continue

        acc.append(comp)
        next_str = "/" + "/".join(acc)

        if missing_depth > 0:
            missing_depth += 1
            continue

        st = _lstat_or_none(next_str)
        if st is None:
            if expect == "output_file" and (is_last or allow_missing_parents):
                missing_depth = 1
                continue
            if expect == "directory" and allow_missing_parents:
                missing_depth = 1
                continue
            raise ValueError(f"Path does not exist: {next_str}")

        if stat.S_ISLNK(st.st_mode):
            raise ValueError(f"Symlink component rejected: {next_str}")

        if not is_last:
            if not stat.S_ISDIR(st.st_mode):
                raise ValueError(f"Non-directory traversal rejected: {next_str}")
        else:
            if expect == "regular_file":
                if not stat.S_ISREG(st.st_mode):
                    raise ValueError(f"Expected regular file: {next_str}")
            elif expect == "directory":
                if not stat.S_ISDIR(st.st_mode):
                    raise ValueError(f"Expected directory: {next_str}")
            elif expect == "output_file":
                if not stat.S_ISREG(st.st_mode):
                    raise ValueError(f"Output target exists and is not a regular file: {next_str}")

    final_str = "/" if not acc else "/" + "/".join(acc)
    if missing_depth == 0:
        final_st = _lstat_or_none(final_str)
        if final_st is None:
            if expect != "output_file":
                raise ValueError(f"Resolved path does not exist: {final_str}")
        else:
            if stat.S_ISLNK(final_st.st_mode):
                raise ValueError(f"Resolved path is a symlink: {final_str}")
            if expect == "regular_file" and not stat.S_ISREG(final_st.st_mode):
                raise ValueError(f"Expected regular file: {final_str}")
            if expect == "directory" and not stat.S_ISDIR(final_st.st_mode):
                raise ValueError(f"Expected directory: {final_str}")
            if expect == "output_file" and not stat.S_ISREG(final_st.st_mode):
                raise ValueError(f"Output target is not a regular file: {final_str}")
    return pathlib.Path(final_str)


def read_regular_file_bytes(
    path: str | pathlib.Path,
    *,
    max_bytes: int = 128 * 1024 * 1024,
    cache: Optional[Dict[str, bytes]] = None,
    cache_key: Optional[str] = None,
    base_dir: Optional[pathlib.Path] = None,
    allow_leading_os_symlinks: bool = True,
) -> bytes:
    """
    Non-blocking regular-file reader with lstat/fstat (st_dev, st_ino) binding
    and optional single-read bytes_cache reuse.
    """
    require_int(max_bytes, "max_bytes")
    if max_bytes <= 0:
        raise ValueError("max_bytes must be positive")
    if cache is not None and cache_key is not None and cache_key in cache:
        return cache[cache_key]

    if type(path) is str:
        raw_str = path
    elif isinstance(path, pathlib.Path):
        raw_str = str(path)
    else:
        raise ValueError(f"path must be str or Path, got {type(path).__name__}")

    resolved = resolve_posix_path_strict(
        raw_str,
        expect="regular_file",
        base_dir=base_dir,
        allow_leading_os_symlinks=allow_leading_os_symlinks,
    )
    resolved_str = str(resolved)
    effective_key = cache_key if cache_key is not None else resolved_str
    if cache is not None and effective_key in cache:
        return cache[effective_key]

    try:
        lst = os.lstat(resolved_str)
    except OSError as exc:
        raise ValueError(f"Cannot lstat regular file {resolved_str}: {exc}") from exc
    if stat.S_ISLNK(lst.st_mode) or not stat.S_ISREG(lst.st_mode):
        raise ValueError(f"Not a regular file: {resolved_str}")

    open_flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    try:
        fd = os.open(resolved_str, open_flags)
    except OSError as exc:
        raise ValueError(f"Cannot open regular file {resolved_str}: {exc}") from exc

    try:
        fst = os.fstat(fd)
        if not stat.S_ISREG(fst.st_mode):
            raise ValueError(f"Opened descriptor is not a regular file: {resolved_str}")
        if (fst.st_dev, fst.st_ino) != (lst.st_dev, lst.st_ino):
            raise ValueError(f"File identity changed during open: {resolved_str}")
        if fst.st_size > max_bytes:
            raise ValueError(f"File exceeds size limit ({max_bytes} bytes): {resolved_str}")

        chunks: List[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValueError(f"File exceeded size limit during read: {resolved_str}")
            chunks.append(chunk)
        data = b"".join(chunks)
    finally:
        os.close(fd)

    if cache is not None:
        cache[effective_key] = data
    return data


# ---------------------------------------------------------------------------
# Strict Hooked JSON Parser & Closed-Schema .zenodo.json Validation
# ---------------------------------------------------------------------------


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Forbidden JSON non-finite constant: {token!r}")


def _parse_json_int_strict(token: str) -> int:
    if token == "-0":
        raise ValueError("JSON negative zero integer (-0) is forbidden")
    if _JSON_INT_RE.fullmatch(token) is None:
        raise ValueError(f"Malformed JSON integer token: {token!r}")
    return int(token)


def _parse_json_float_strict(token: str) -> float:
    try:
        dec = decimal.Decimal(token)
    except decimal.InvalidOperation as exc:
        raise ValueError(f"Malformed JSON float token: {token!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"Non-finite JSON float token: {token!r}")
    if dec == 0 and token.startswith("-"):
        raise ValueError("JSON negative zero float (-0.0) is forbidden")
    val = float(token)
    if not math.isfinite(val):
        raise ValueError(f"JSON float overflow: {token!r}")
    if dec != 0 and val == 0.0:
        raise ValueError(f"JSON float underflow to zero: {token!r}")
    if val == 0.0 and math.copysign(1.0, val) < 0.0:
        raise ValueError("JSON negative zero float is forbidden")
    return val


def _validate_json_string(value: str, label: str) -> None:
    if _STRICT_SINGLE_LINE_STR_RE.fullmatch(value) is None:
        raise ValueError(f"{label}: string contains forbidden control character or surrogate")


def _object_pairs_no_dupes(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, val in pairs:
        _validate_json_string(key, "JSON key")
        if key in out:
            raise ValueError(f"Duplicate JSON object key: {key!r}")
        out[key] = val
    return out


def _audit_json_value(value: Any, label: str) -> None:
    if type(value) is str:
        _validate_json_string(value, label)
    elif type(value) is list:
        for item in value:
            _audit_json_value(item, label)
    elif type(value) is dict:
        for k, v in value.items():
            _validate_json_string(k, label)
            _audit_json_value(v, label)
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError(f"{label}: non-finite float")
        if value == 0.0 and math.copysign(1.0, value) < 0.0:
            raise ValueError(f"{label}: negative zero float")


def parse_json_strict(text: str, label: str = "json") -> Any:
    """Parse JSON text strictly rejecting NaN/Inf/-0/underflow/overflow/dupes/controls."""
    require_str(text, "text")
    if "\x00" in text or "\r" in text:
        raise ValueError(f"{label}: NUL or CR forbidden in JSON")
    if _STRICT_TEXT_NO_TAB_RE.fullmatch(text) is None:
        raise ValueError(f"{label}: forbidden control character or surrogate in JSON text")
    try:
        parsed = json.loads(
            text,
            parse_constant=_reject_json_constant,
            parse_int=_parse_json_int_strict,
            parse_float=_parse_json_float_strict,
            object_pairs_hook=_object_pairs_no_dupes,
        )
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"{label}: JSON parse failure: {exc}") from exc
    _audit_json_value(parsed, label)
    return parsed


def parse_json_bytes_strict(
    raw: bytes, label: str = "json", *, require_trailing_lf: bool = True
) -> Any:
    """Decode raw bytes as strict UTF-8 LF-only and parse with strict JSON hooks."""
    text = decode_utf8_lf_strict(
        raw, label=label, allow_tab=False, require_trailing_lf=require_trailing_lf
    )
    return parse_json_strict(text, label=label)


def dumps_json_strict(obj: Any) -> str:
    """Serialize JSON strictly with allow_nan=False and LF termination."""
    return json.dumps(obj, allow_nan=False, ensure_ascii=False, indent=2) + "\n"


def validate_orcid_iso7064(orcid: str) -> None:
    """Validate ASCII ORCID format and ISO 7064 MOD 11-2 checksum."""
    require_str(orcid, "orcid")
    if _ORCID_RE.fullmatch(orcid) is None:
        raise ValueError(f"Malformed ASCII ORCID: {orcid!r}")
    digits = orcid.replace("-", "")
    total = 0
    for ch in digits[:-1]:
        total = (total + (ord(ch) - ord("0"))) * 2
    rem = total % 11
    result = (12 - rem) % 11
    expected_check = "X" if result == 10 else str(result)
    if digits[-1] != expected_check:
        raise ValueError(
            f"ORCID ISO 7064 MOD 11-2 checksum mismatch for {orcid!r}: "
            f"expected {expected_check}, got {digits[-1]}"
        )


def validate_zenodo_metadata(
    raw: bytes, *, expected_version: str = RELEASE_VERSION
) -> Dict[str, Any]:
    """Closed-schema validator for .zenodo.json including ORCID checksum."""
    require_str(expected_version, "expected_version")
    data = parse_json_bytes_strict(raw, label=".zenodo.json", require_trailing_lf=True)
    if type(data) is not dict:
        raise ValueError(".zenodo.json: root must be a JSON object")
    keys = frozenset(data.keys())
    if keys != _ZENODO_ROOT_KEYS:
        extra = sorted(keys - _ZENODO_ROOT_KEYS)
        missing = sorted(_ZENODO_ROOT_KEYS - keys)
        raise ValueError(f".zenodo.json: schema key mismatch (missing={missing}, extra={extra})")

    for field in ("title", "upload_type", "version", "license", "description"):
        val = data[field]
        if type(val) is not str or not val.strip() or val != val.strip():
            raise ValueError(f".zenodo.json: field {field!r} must be a trimmed non-empty string")
        if "\u2014" in val or "\u2013" in val:
            raise ValueError(f".zenodo.json: field {field!r} contains forbidden dash character")

    if data["upload_type"] != "software":
        raise ValueError(f".zenodo.json: unexpected upload_type {data['upload_type']!r}")
    if _SEMVER_TAG_RE.fullmatch(data["version"]) is None:
        raise ValueError(f".zenodo.json: invalid version format {data['version']!r}")
    if data["version"] != expected_version:
        raise ValueError(
            f".zenodo.json: expected version {expected_version!r}, got {data['version']!r}"
        )
    if data["license"] != "MIT":
        raise ValueError(f".zenodo.json: unexpected license {data['license']!r}")

    creators = data["creators"]
    if type(creators) is not list or len(creators) != 1:
        raise ValueError(".zenodo.json: creators must be a 1-element list")
    creator = creators[0]
    if type(creator) is not dict or frozenset(creator.keys()) != _ZENODO_CREATOR_KEYS:
        raise ValueError(".zenodo.json: creator object schema mismatch")
    for field in ("name", "affiliation", "orcid"):
        val = creator[field]
        if type(val) is not str or not val.strip() or val != val.strip():
            raise ValueError(f".zenodo.json: creator.{field} must be a trimmed non-empty string")
    if creator["name"] != CANONICAL_CREATOR_NAME:
        raise ValueError(f".zenodo.json: unexpected creator name {creator['name']!r}")
    validate_orcid_iso7064(creator["orcid"])
    if creator["orcid"] != CANONICAL_ORCID:
        raise ValueError(f".zenodo.json: unexpected creator ORCID {creator['orcid']!r}")

    keywords = data["keywords"]
    if type(keywords) is not list or not keywords:
        raise ValueError(".zenodo.json: keywords must be a non-empty list")
    seen_kw: Set[str] = set()
    for kw in keywords:
        if type(kw) is not str or not kw.strip() or kw != kw.strip():
            raise ValueError(".zenodo.json: each keyword must be a trimmed non-empty string")
        if kw in seen_kw:
            raise ValueError(f".zenodo.json: duplicate keyword {kw!r}")
        seen_kw.add(kw)

    rel_ids = data["related_identifiers"]
    if type(rel_ids) is not list or not rel_ids:
        raise ValueError(".zenodo.json: related_identifiers must be a non-empty list")
    seen_rel: Set[str] = set()
    for item in rel_ids:
        if type(item) is not dict or frozenset(item.keys()) != _ZENODO_RELATED_KEYS:
            raise ValueError(".zenodo.json: related_identifiers entry schema mismatch")
        ident = item["identifier"]
        relation = item["relation"]
        scheme = item["scheme"]
        for fname, fval in (("identifier", ident), ("relation", relation), ("scheme", scheme)):
            if type(fval) is not str or not fval.strip() or fval != fval.strip():
                raise ValueError(f".zenodo.json: related_identifiers.{fname} invalid")
        if relation not in _ZENODO_RELATIONS:
            raise ValueError(f".zenodo.json: unsupported relation {relation!r}")
        if scheme not in _ZENODO_SCHEMES:
            raise ValueError(f".zenodo.json: unsupported scheme {scheme!r}")
        if scheme == "doi" and _DOI_RE.fullmatch(ident) is None:
            raise ValueError(f".zenodo.json: malformed DOI {ident!r}")
        if scheme == "arxiv" and _ARXIV_RE.fullmatch(ident) is None:
            raise ValueError(f".zenodo.json: malformed arXiv ID {ident!r}")
        if ident in seen_rel:
            raise ValueError(f".zenodo.json: duplicate related identifier {ident!r}")
        seen_rel.add(ident)

    return data


# ---------------------------------------------------------------------------
# Full PNG Structural + CRC + Zlib + Scanline + Palette-Bounds + Pillow Check
# ---------------------------------------------------------------------------


def _paeth_predictor(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter_scanline(
    ftype: int, raw_row: memoryview, prev_row: bytearray, bpp: int
) -> bytearray:
    require_int(ftype, "ftype")
    require_int(bpp, "bpp")
    if bpp <= 0:
        raise ValueError(f"PNG bytes-per-pixel must be positive: {bpp}")
    row_len = len(raw_row)
    out = bytearray(row_len)
    if ftype == 0:
        out[:] = raw_row
    elif ftype == 1:
        for i in range(row_len):
            a = out[i - bpp] if i >= bpp else 0
            out[i] = (raw_row[i] + a) & 0xFF
    elif ftype == 2:
        for i in range(row_len):
            out[i] = (raw_row[i] + prev_row[i]) & 0xFF
    elif ftype == 3:
        for i in range(row_len):
            a = out[i - bpp] if i >= bpp else 0
            out[i] = (raw_row[i] + ((a + prev_row[i]) >> 1)) & 0xFF
    elif ftype == 4:
        for i in range(row_len):
            a = out[i - bpp] if i >= bpp else 0
            b = prev_row[i]
            c = prev_row[i - bpp] if i >= bpp else 0
            out[i] = (raw_row[i] + _paeth_predictor(a, b, c)) & 0xFF
    else:
        raise ValueError(f"Invalid PNG filter type: {ftype}")
    return out


def _check_palette_row_indices(
    recon: bytearray, width: int, bit_depth: int, palette_entries: int
) -> None:
    require_int(width, "width")
    require_int(bit_depth, "bit_depth")
    require_int(palette_entries, "palette_entries")
    if width <= 0:
        raise ValueError(f"PNG width must be positive: {width}")
    if palette_entries <= 0:
        raise ValueError(f"PNG palette_entries must be positive: {palette_entries}")
    if bit_depth == 8:
        for idx in recon[:width]:
            if idx >= palette_entries:
                raise ValueError(
                    f"PNG palette index {idx} out of bounds (palette size {palette_entries})"
                )
    elif bit_depth == 4:
        px = 0
        for byte_val in recon:
            if px < width:
                if (byte_val >> 4) >= palette_entries:
                    raise ValueError("PNG 4-bit palette index out of bounds")
                px += 1
            if px < width:
                if (byte_val & 0x0F) >= palette_entries:
                    raise ValueError("PNG 4-bit palette index out of bounds")
                px += 1
    elif bit_depth == 2:
        px = 0
        for byte_val in recon:
            for shift in (6, 4, 2, 0):
                if px >= width:
                    break
                if ((byte_val >> shift) & 0x03) >= palette_entries:
                    raise ValueError("PNG 2-bit palette index out of bounds")
                px += 1
    elif bit_depth == 1:
        px = 0
        for byte_val in recon:
            for shift in range(7, -1, -1):
                if px >= width:
                    break
                if ((byte_val >> shift) & 0x01) >= palette_entries:
                    raise ValueError("PNG 1-bit palette index out of bounds")
                px += 1
    else:
        raise ValueError(f"Invalid indexed PNG bit depth: {bit_depth}")


def validate_png_bytes(
    raw: bytes,
    *,
    expected_size: Optional[Tuple[int, int]] = None,
    expected_mode: Optional[str] = None,
    require_pillow: bool = True,
    max_decompressed_bytes: int = 128 * 1024 * 1024,
) -> Dict[str, Any]:
    """
    Validate PNG bytes structurally (signature, chunks, CRC32, IHDR/PLTE/IDAT/IEND
    ordering, zlib stream exact length and EOF, scanline filter bytes, palette
    bounds) and via Pillow verify() + load().
    """
    if type(raw) is not bytes:
        raise ValueError(f"PNG payload must be bytes, got {type(raw).__name__}")
    require_bool(require_pillow, "require_pillow")
    require_int(max_decompressed_bytes, "max_decompressed_bytes")
    if max_decompressed_bytes <= 0:
        raise ValueError("max_decompressed_bytes must be positive")
    if expected_size is not None:
        if type(expected_size) is not tuple or len(expected_size) != 2:
            raise ValueError("expected_size must be a 2-tuple of positive exact ints")
        exp_w, exp_h = expected_size
        require_int(exp_w, "expected_size[0]")
        require_int(exp_h, "expected_size[1]")
        if exp_w <= 0 or exp_h <= 0:
            raise ValueError("expected_size dimensions must be positive exact ints")
    if expected_mode is not None:
        if type(expected_mode) is not str or not expected_mode:
            raise ValueError("expected_mode must be a non-empty str")

    if len(raw) < 8 or raw[:8] != _PNG_SIG:
        raise ValueError("Invalid PNG signature")

    pos = 8
    total_len = len(raw)
    chunk_index = 0
    seen_ihdr = False
    seen_plte = False
    seen_trns = False
    seen_phys = False
    seen_idat = False
    seen_iend = False
    prev_was_idat = False

    width = 0
    height = 0
    bit_depth = 0
    color_type = 0
    interlace = 0
    channels = 0
    palette_entries = 0
    idat_parts: List[bytes] = []

    while pos < total_len:
        if pos + 12 > total_len:
            raise ValueError("Truncated PNG chunk header")
        length = struct.unpack(">I", raw[pos : pos + 4])[0]
        if length > 0x7FFFFFFF:
            raise ValueError("PNG chunk length exceeds 31-bit limit")
        ctype_bytes = raw[pos + 4 : pos + 8]
        data_start = pos + 8
        data_end = data_start + length
        crc_end = data_end + 4
        if crc_end > total_len:
            raise ValueError("Truncated PNG chunk payload or CRC")
        try:
            ctype = ctype_bytes.decode("ascii")
        except UnicodeDecodeError as exc:
            raise ValueError("Non-ASCII PNG chunk type") from exc
        if _PNG_CHUNK_TYPE_RE.fullmatch(ctype) is None:
            raise ValueError(f"Invalid PNG chunk type: {ctype!r}")

        cdata = raw[data_start:data_end]
        expected_crc = struct.unpack(">I", raw[data_end:crc_end])[0]
        actual_crc = zlib.crc32(ctype_bytes + cdata) & 0xFFFFFFFF
        if actual_crc != expected_crc:
            raise ValueError(f"PNG CRC32 mismatch in chunk {ctype!r}")

        if seen_iend:
            raise ValueError("Trailing PNG chunk after IEND")

        if chunk_index == 0:
            if ctype != "IHDR":
                raise ValueError(f"First PNG chunk must be IHDR, got {ctype!r}")
        elif ctype == "IHDR":
            raise ValueError("Duplicate PNG IHDR chunk")

        if ctype == "IHDR":
            if length != 13:
                raise ValueError(f"Invalid IHDR length: {length}")
            width, height, bit_depth, color_type, comp, flt, interlace = struct.unpack(
                ">IIBBBBB", cdata
            )
            if width <= 0 or height <= 0:
                raise ValueError("PNG dimensions must be positive")
            if comp != 0 or flt != 0 or interlace not in (0, 1):
                raise ValueError("Unsupported PNG IHDR compression/filter/interlace")
            if color_type not in _PNG_ALLOWED_BIT_DEPTHS:
                raise ValueError(f"Invalid PNG color type: {color_type}")
            allowed_depths, channels = _PNG_ALLOWED_BIT_DEPTHS[color_type]
            if bit_depth not in allowed_depths:
                raise ValueError(
                    f"Invalid PNG bit depth {bit_depth} for color type {color_type}"
                )
            seen_ihdr = True
            prev_was_idat = False
        elif ctype == "PLTE":
            if seen_plte or seen_idat:
                raise ValueError("Duplicate or misplaced PNG PLTE chunk")
            if color_type in (0, 4):
                raise ValueError("PLTE chunk forbidden for grayscale PNG")
            if length == 0 or length % 3 != 0:
                raise ValueError(f"Invalid PNG PLTE length: {length}")
            palette_entries = length // 3
            max_entries = min(256, 1 << bit_depth) if color_type == 3 else 256
            if palette_entries > max_entries:
                raise ValueError(
                    f"PNG PLTE has {palette_entries} entries, max {max_entries}"
                )
            seen_plte = True
            prev_was_idat = False
        elif ctype == "tRNS":
            if seen_trns or seen_idat:
                raise ValueError("Duplicate or misplaced PNG tRNS chunk")
            if color_type == 0:
                if length != 2:
                    raise ValueError(f"PNG grayscale tRNS chunk must have length 2, got {length}")
            elif color_type == 2:
                if length != 6:
                    raise ValueError(f"PNG RGB tRNS chunk must have length 6, got {length}")
            elif color_type == 3:
                if not seen_plte:
                    raise ValueError("tRNS before PLTE in indexed PNG")
                if length > palette_entries:
                    raise ValueError("PNG tRNS exceeds PLTE entries")
            else:
                raise ValueError(
                    f"PNG tRNS chunk forbidden for color type {color_type} with alpha channel"
                )
            seen_trns = True
            prev_was_idat = False
        elif ctype == "pHYs":
            if seen_phys or seen_idat:
                raise ValueError("Duplicate or misplaced PNG pHYs chunk")
            if length != 9 or cdata[8] not in (0, 1):
                raise ValueError("Invalid PNG pHYs chunk")
            seen_phys = True
            prev_was_idat = False
        elif ctype == "IDAT":
            if seen_idat and not prev_was_idat:
                raise ValueError("Non-contiguous PNG IDAT chunks")
            if color_type == 3 and not seen_plte:
                raise ValueError("Indexed PNG missing PLTE before IDAT")
            idat_parts.append(cdata)
            seen_idat = True
            prev_was_idat = True
        elif ctype == "IEND":
            if length != 0:
                raise ValueError("PNG IEND chunk must have length 0")
            seen_iend = True
            prev_was_idat = False
        else:
            if (ord(ctype[0]) & 0x20) == 0:
                raise ValueError(f"Unknown critical PNG chunk: {ctype!r}")
            prev_was_idat = False

        pos = crc_end
        chunk_index += 1

    if not seen_ihdr or not seen_idat or not seen_iend:
        raise ValueError("PNG missing required IHDR, IDAT, or IEND chunk")
    if pos != total_len:
        raise ValueError("Trailing bytes after PNG IEND")

    if expected_size is not None:
        if (width, height) != expected_size:
            raise ValueError(
                f"PNG size mismatch: expected {expected_size}, got {(width, height)}"
            )

    # Compute exact scanline geometry and expected uncompressed byte count.
    pass_specs: List[Tuple[int, int, int]] = []
    expected_decompressed = 0
    if interlace == 0:
        row_bytes = (width * channels * bit_depth + 7) // 8
        pass_specs.append((width, height, row_bytes))
        expected_decompressed = height * (1 + row_bytes)
    else:
        for x0, y0, dx, dy in _ADAM7_PASSES:
            pw = (width - x0 + dx - 1) // dx if width > x0 else 0
            ph = (height - y0 + dy - 1) // dy if height > y0 else 0
            if pw > 0 and ph > 0:
                row_bytes = (pw * channels * bit_depth + 7) // 8
                pass_specs.append((pw, ph, row_bytes))
                expected_decompressed += ph * (1 + row_bytes)

    if expected_decompressed > max_decompressed_bytes:
        raise ValueError("PNG decompressed image size exceeds safety limit")

    idat_bytes = b"".join(idat_parts)
    decomp = zlib.decompressobj()
    try:
        decompressed = decomp.decompress(idat_bytes, expected_decompressed + 1)
        tail = decomp.flush()
    except zlib.error as exc:
        raise ValueError(f"PNG zlib decompression failure: {exc}") from exc
    if tail:
        decompressed += tail
    if not decomp.eof or decomp.unused_data:
        raise ValueError("PNG zlib stream incomplete or has trailing unused data")
    if len(decompressed) != expected_decompressed:
        raise ValueError(
            f"PNG decompressed byte length mismatch: expected {expected_decompressed}, "
            f"got {len(decompressed)}"
        )

    # Validate every scanline filter byte and verify palette index bounds for indexed PNGs.
    mv = memoryview(decompressed)
    offset = 0
    bpp = max(1, (channels * bit_depth + 7) // 8)
    for pw, ph, row_bytes in pass_specs:
        prev_row = bytearray(row_bytes)
        for _ in range(ph):
            ftype = mv[offset]
            offset += 1
            if ftype not in (0, 1, 2, 3, 4):
                raise ValueError(f"Invalid PNG scanline filter byte: {ftype}")
            raw_row = mv[offset : offset + row_bytes]
            offset += row_bytes
            if color_type == 3:
                recon = _unfilter_scanline(ftype, raw_row, prev_row, bpp)
                _check_palette_row_indices(recon, pw, bit_depth, palette_entries)
                prev_row = recon
    if offset != expected_decompressed:
        raise ValueError("PNG scanline traversal did not match expected length")

    pillow_mode: Optional[str] = None
    try:
        from PIL import Image  # type: ignore[import-not-found]
    except ImportError as exc:
        if require_pillow:
            raise ValueError("Pillow (PIL) is required for full PNG verification") from exc
    else:
        try:
            with Image.open(io.BytesIO(raw)) as im_v:
                im_v.verify()
            with Image.open(io.BytesIO(raw)) as im_l:
                if im_l.format != "PNG":
                    raise ValueError(f"Pillow decoded unexpected format: {im_l.format!r}")
                if im_l.size != (width, height):
                    raise ValueError(
                        f"Pillow dimension mismatch: {im_l.size} != {(width, height)}"
                    )
                pillow_mode = im_l.mode
                im_l.load()
                if pillow_mode == "P":
                    pal = im_l.getpalette()
                    if pal is None or len(pal) % 3 != 0 or len(pal) == 0:
                        raise ValueError("Pillow indexed PNG missing valid palette")
                    pil_entries = len(pal) // 3
                    for px_idx in im_l.getdata():
                        if type(px_idx) is not int or px_idx < 0 or px_idx >= pil_entries:
                            raise ValueError("Pillow indexed PNG pixel out of palette bounds")
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Pillow PNG verification failed: {exc}") from exc

        if expected_mode is not None and pillow_mode != expected_mode:
            raise ValueError(
                f"PNG mode mismatch: expected {expected_mode!r}, got {pillow_mode!r}"
            )

    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "mode": pillow_mode,
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


# ---------------------------------------------------------------------------
# Strict .git Validation & Zero-Exclusion Repository Inventory Scan
# ---------------------------------------------------------------------------


def _validate_git_ref_component(comp: str) -> None:
    if not comp:
        raise ValueError("Empty git ref component")
    if _GIT_REF_ASCII_RE.fullmatch(comp) is None:
        raise ValueError(f"Non-ASCII or whitespace git ref component: {comp!r}")
    for forbidden in ("~", "^", ":", "?", "*", "[", "\\", "@{", ".."):
        if forbidden in comp:
            raise ValueError(f"Forbidden token {forbidden!r} in git ref component: {comp!r}")
    if comp == "@":
        raise ValueError("Single '@' is forbidden as git ref component")
    if comp.startswith(".") or comp.endswith("."):
        raise ValueError(f"Git ref component must not start or end with '.': {comp!r}")
    if comp.endswith(".lock"):
        raise ValueError(f"Git ref component must not end with '.lock': {comp!r}")


def _validate_git_ref_name(refname: str) -> None:
    """Validate a git ref name strictly (rejecting trailing '.', '.lock', '..', etc.)."""
    require_str(refname, "refname")
    if not refname:
        raise ValueError("Empty git ref name")
    if _GIT_REF_ASCII_RE.fullmatch(refname) is None:
        raise ValueError(f"Invalid characters in git ref name: {refname!r}")
    if refname.startswith("/") or refname.endswith("/"):
        raise ValueError(f"Git ref name must not start or end with '/': {refname!r}")
    if "//" in refname or ".." in refname or "@{" in refname:
        raise ValueError(f"Forbidden sequence in git ref name: {refname!r}")
    if refname == "@":
        raise ValueError("Git ref name must not be '@'")
    if refname.endswith(".") or refname.endswith(".lock"):
        raise ValueError(f"Git ref name must not end with '.' or '.lock': {refname!r}")
    parts = refname.split("/")
    if len(parts) < 2 or parts[0] != "refs":
        raise ValueError(f"Git ref name must start with 'refs/': {refname!r}")
    for comp in parts:
        _validate_git_ref_component(comp)


def _raise_walk_error(err: OSError) -> None:
    raise ValueError(f"Unreadable repository directory: {err}")


def _audit_no_symlinks_or_py_in_tree(root_dir: pathlib.Path, label: str) -> None:
    """Verify every entry in a directory tree is a readable dir or regular file, zero symlinks or .py."""
    for dirpath, dirnames, filenames in os.walk(
        str(root_dir), topdown=True, onerror=_raise_walk_error, followlinks=False
    ):
        cur = pathlib.Path(dirpath)
        for dname in list(dirnames):
            dpath = cur / dname
            st = _lstat_or_none(str(dpath))
            if st is None or stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                raise ValueError(f"{label}: symlink or non-directory rejected: {dpath}")
        for fname in filenames:
            if fname.lower().endswith(".py"):
                raise ValueError(f"{label}: Python file forbidden inside .git: {cur / fname}")
            fpath = cur / fname
            st = _lstat_or_none(str(fpath))
            if st is None or stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
                raise ValueError(f"{label}: symlink or non-regular file rejected: {fpath}")
            # Confirm readable without blocking.
            read_regular_file_bytes(fpath, max_bytes=256 * 1024 * 1024)


def validate_git_directory(git_dir: pathlib.Path) -> None:
    """Strictly validate .git structure, HEAD, config, objects, and refs."""
    st_git = _lstat_or_none(str(git_dir))
    if st_git is None or stat.S_ISLNK(st_git.st_mode) or not stat.S_ISDIR(st_git.st_mode):
        raise ValueError(f".git must be a real directory (not symlink or file): {git_dir}")

    try:
        top_entries = sorted(os.listdir(str(git_dir)))
    except OSError as exc:
        raise ValueError(f"Cannot list .git directory: {exc}") from exc

    seen_top: Set[str] = set()
    for name in top_entries:
        if name.lower().endswith(".py"):
            raise ValueError(f".git: Python file forbidden: {name}")
        entry_path = git_dir / name
        st = _lstat_or_none(str(entry_path))
        if st is None or stat.S_ISLNK(st.st_mode):
            raise ValueError(f".git: symlink rejected: {entry_path}")
        if stat.S_ISDIR(st.st_mode):
            if name not in _ALLOWED_GIT_TOP_LEVEL_DIRS:
                raise ValueError(f".git: disallowed top-level directory: {name!r}")
        elif stat.S_ISREG(st.st_mode):
            if name not in _ALLOWED_GIT_TOP_LEVEL_FILES:
                raise ValueError(f".git: disallowed top-level file: {name!r}")
        else:
            raise ValueError(f".git: non-regular entry rejected: {entry_path}")
        seen_top.add(name)

    for mandatory in ("HEAD", "config", "objects", "refs"):
        if mandatory not in seen_top:
            raise ValueError(f".git: missing mandatory entry {mandatory!r}")

    # 1. Validate .git/HEAD
    head_raw = read_regular_file_bytes(git_dir / "HEAD", max_bytes=4096)
    head_lines = split_lf_lines(
        decode_utf8_lf_strict(head_raw, label=".git/HEAD", require_trailing_lf=True),
        require_trailing_lf=True,
    )
    if len(head_lines) != 1:
        raise ValueError(".git/HEAD must contain exactly one line")
    head_line = head_lines[0]
    if head_line.startswith("ref: "):
        _validate_git_ref_name(head_line[5:])
    elif _HEX40_RE.fullmatch(head_line) is None:
        raise ValueError(f".git/HEAD invalid content: {head_line!r}")

    # 2. Validate .git/config contains [core]
    cfg_raw = read_regular_file_bytes(git_dir / "config", max_bytes=1024 * 1024)
    cfg_lines = split_lf_lines(
        decode_utf8_lf_strict(
            cfg_raw, label=".git/config", allow_tab=True, require_trailing_lf=True
        ),
        require_trailing_lf=True,
    )
    if not any(_GIT_CORE_HEADER_RE.fullmatch(ln) is not None for ln in cfg_lines):
        raise ValueError(".git/config missing [core] section")

    # 3. Validate .git/packed-refs if present
    if "packed-refs" in seen_top:
        pr_raw = read_regular_file_bytes(git_dir / "packed-refs", max_bytes=16 * 1024 * 1024)
        pr_lines = split_lf_lines(
            decode_utf8_lf_strict(
                pr_raw, label=".git/packed-refs", allow_tab=False, require_trailing_lf=True
            ),
            require_trailing_lf=True,
        )
        for ln in pr_lines:
            if not ln or ln.startswith("#"):
                continue
            if _GIT_PEELED_LINE_RE.fullmatch(ln) is not None:
                continue
            m_pr = _GIT_PACKED_REF_LINE_RE.fullmatch(ln)
            if m_pr is None:
                raise ValueError(f".git/packed-refs malformed line: {ln!r}")
            _validate_git_ref_name(m_pr.group(2))

    # 4. Validate remaining top-level regular files are readable
    for name in seen_top:
        if name in _ALLOWED_GIT_TOP_LEVEL_FILES and name not in ("HEAD", "config", "packed-refs"):
            read_regular_file_bytes(git_dir / name, max_bytes=64 * 1024 * 1024)

    # 5. Validate .git/objects/
    objects_dir = git_dir / "objects"
    try:
        obj_entries = sorted(os.listdir(str(objects_dir)))
    except OSError as exc:
        raise ValueError(f"Cannot list .git/objects: {exc}") from exc

    for oname in obj_entries:
        opath = objects_dir / oname
        ost = _lstat_or_none(str(opath))
        if ost is None or stat.S_ISLNK(ost.st_mode) or not stat.S_ISDIR(ost.st_mode):
            raise ValueError(f".git/objects: disallowed non-directory entry: {opath}")
        if oname == "info":
            try:
                info_entries = sorted(os.listdir(str(opath)))
            except OSError as exc:
                raise ValueError(f"Cannot list .git/objects/info: {exc}") from exc
            for iname in info_entries:
                ipath = opath / iname
                ist = _lstat_or_none(str(ipath))
                if ist is None or stat.S_ISLNK(ist.st_mode):
                    raise ValueError(f".git/objects/info: symlink rejected: {ipath}")
                if iname == "commit-graphs":
                    if not stat.S_ISDIR(ist.st_mode):
                        raise ValueError(".git/objects/info/commit-graphs must be a directory")
                    try:
                        cg_entries = sorted(os.listdir(str(ipath)))
                    except OSError as exc:
                        raise ValueError(f"Cannot list commit-graphs: {exc}") from exc
                    for cg_name in cg_entries:
                        cg_path = ipath / cg_name
                        cg_st = _lstat_or_none(str(cg_path))
                        if (
                            cg_st is None
                            or stat.S_ISLNK(cg_st.st_mode)
                            or not stat.S_ISREG(cg_st.st_mode)
                        ):
                            raise ValueError(
                                f".git/objects/info/commit-graphs: non-regular entry {cg_path}"
                            )
                        if _GIT_COMMIT_GRAPH_FILE_RE.fullmatch(cg_name) is None:
                            raise ValueError(
                                f".git/objects/info/commit-graphs: disallowed file {cg_name!r}"
                            )
                        read_regular_file_bytes(cg_path, max_bytes=64 * 1024 * 1024)
                else:
                    if not stat.S_ISREG(ist.st_mode):
                        raise ValueError(f".git/objects/info: non-regular entry {ipath}")
                    if iname not in _ALLOWED_GIT_OBJECTS_INFO_FILES:
                        raise ValueError(f".git/objects/info: disallowed file {iname!r}")
                    read_regular_file_bytes(ipath, max_bytes=64 * 1024 * 1024)
        elif oname == "pack":
            try:
                pack_entries = sorted(os.listdir(str(opath)))
            except OSError as exc:
                raise ValueError(f"Cannot list .git/objects/pack: {exc}") from exc
            for pname in pack_entries:
                ppath = opath / pname
                pst = _lstat_or_none(str(ppath))
                if pst is None or stat.S_ISLNK(pst.st_mode) or not stat.S_ISREG(pst.st_mode):
                    raise ValueError(f".git/objects/pack: disallowed non-regular entry: {ppath}")
                if _GIT_PACK_FILE_RE.fullmatch(pname) is None:
                    raise ValueError(f".git/objects/pack: disallowed file: {pname!r}")
                read_regular_file_bytes(ppath, max_bytes=256 * 1024 * 1024)
        elif _HEX2_RE.fullmatch(oname) is not None:
            try:
                fan_entries = sorted(os.listdir(str(opath)))
            except OSError as exc:
                raise ValueError(f"Cannot list .git/objects/{oname}: {exc}") from exc
            for fname in fan_entries:
                fpath = opath / fname
                fst = _lstat_or_none(str(fpath))
                if fst is None or stat.S_ISLNK(fst.st_mode) or not stat.S_ISREG(fst.st_mode):
                    raise ValueError(f".git/objects/{oname}: non-regular entry: {fpath}")
                if _HEX38_RE.fullmatch(fname) is None:
                    raise ValueError(f".git/objects/{oname}: invalid loose object name: {fname!r}")
                read_regular_file_bytes(fpath, max_bytes=64 * 1024 * 1024)
        else:
            raise ValueError(f".git/objects: disallowed directory: {oname!r}")

    # 6. Validate EVERY loose ref beneath .git/refs/
    refs_dir = git_dir / "refs"
    for dirpath, dirnames, filenames in os.walk(
        str(refs_dir), topdown=True, onerror=_raise_walk_error, followlinks=False
    ):
        cur = pathlib.Path(dirpath)
        for dname in list(dirnames):
            dpath = cur / dname
            dst = _lstat_or_none(str(dpath))
            if dst is None or stat.S_ISLNK(dst.st_mode) or not stat.S_ISDIR(dst.st_mode):
                raise ValueError(f".git/refs: symlink or non-directory rejected: {dpath}")
            _validate_git_ref_component(dname)
        for fname in filenames:
            if fname.lower().endswith(".py"):
                raise ValueError(f".git/refs: Python file forbidden: {cur / fname}")
            fpath = cur / fname
            fst = _lstat_or_none(str(fpath))
            if fst is None or stat.S_ISLNK(fst.st_mode) or not stat.S_ISREG(fst.st_mode):
                raise ValueError(f".git/refs: symlink or non-regular file rejected: {fpath}")
            rel_ref = "refs/" + fpath.relative_to(refs_dir).as_posix()
            _validate_git_ref_name(rel_ref)
            ref_raw = read_regular_file_bytes(fpath, max_bytes=4096)
            ref_lines = split_lf_lines(
                decode_utf8_lf_strict(ref_raw, label=f".git/{rel_ref}", require_trailing_lf=True),
                require_trailing_lf=True,
            )
            if len(ref_lines) != 1:
                raise ValueError(f".git/{rel_ref} must contain a single line")
            rline = ref_lines[0]
            if rline.startswith("ref: "):
                _validate_git_ref_name(rline[5:])
            elif _HEX40_RE.fullmatch(rline) is None:
                raise ValueError(f".git/{rel_ref} invalid object id: {rline!r}")

    # 7. Validate optional .git/info, .git/hooks, .git/logs, .git/branches
    if "info" in seen_top:
        info_root = git_dir / "info"
        try:
            entries = sorted(os.listdir(str(info_root)))
        except OSError as exc:
            raise ValueError(f"Cannot list .git/info: {exc}") from exc
        for iname in entries:
            if iname.lower().endswith(".py"):
                raise ValueError(f".git/info: Python file forbidden: {iname}")
            ipath = info_root / iname
            ist = _lstat_or_none(str(ipath))
            if ist is None or stat.S_ISLNK(ist.st_mode) or not stat.S_ISREG(ist.st_mode):
                raise ValueError(f".git/info: non-regular entry rejected: {ipath}")
            if iname not in _ALLOWED_GIT_INFO_FILES:
                raise ValueError(f".git/info: disallowed file: {iname!r}")
            read_regular_file_bytes(ipath, max_bytes=16 * 1024 * 1024)

    for opt_dir in ("hooks", "logs", "branches"):
        if opt_dir in seen_top:
            _audit_no_symlinks_or_py_in_tree(git_dir / opt_dir, f".git/{opt_dir}")


def scan_repository_inventory(
    repo_root: pathlib.Path,
    expected_files: FrozenSet[str] = EXPECTED_TRACKED_FILES,
    *,
    allow_git_dir: bool = True,
) -> None:
    """
    Fail-closed zero-exclusion recursive inventory scan.
    Rejects extra, untracked, missing, symlink, non-regular, or unreadable
    files and directories, and validates .git strictly when present.
    """
    expected_all = set(expected_files) | {"SHA256SUMS"}
    expected_dirs: Set[str] = set()
    for rel in expected_all:
        parts = rel.split("/")
        for i in range(1, len(parts)):
            expected_dirs.add("/".join(parts[:i]))

    found_files: Set[str] = set()
    found_dirs: Set[str] = set()

    for dirpath, dirnames, filenames in os.walk(
        str(repo_root), topdown=True, onerror=_raise_walk_error, followlinks=False
    ):
        cur = pathlib.Path(dirpath)
        rel_cur = "" if cur == repo_root else cur.relative_to(repo_root).as_posix()

        for dname in list(dirnames):
            dpath = cur / dname
            st = _lstat_or_none(str(dpath))
            if st is None or stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                raise ValueError(f"Repository contains symlink or invalid directory: {dpath}")
            rel_d = dname if not rel_cur else f"{rel_cur}/{dname}"
            if rel_d == ".git" and allow_git_dir:
                validate_git_directory(dpath)
                dirnames.remove(dname)
                continue
            if rel_d not in expected_dirs:
                raise ValueError(f"Unexpected repository directory: {rel_d}")
            found_dirs.add(rel_d)

        for fname in filenames:
            fpath = cur / fname
            st = _lstat_or_none(str(fpath))
            if st is None or stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
                raise ValueError(f"Repository contains symlink or non-regular file: {fpath}")
            rel_f = fname if not rel_cur else f"{rel_cur}/{fname}"
            if rel_f not in expected_all:
                raise ValueError(f"Unexpected repository file: {rel_f}")
            found_files.add(rel_f)

    missing_files = sorted(expected_all - found_files)
    if missing_files:
        raise ValueError(f"Missing expected repository files: {missing_files}")
    missing_dirs = sorted(expected_dirs - found_dirs)
    if missing_dirs:
        raise ValueError(f"Missing expected repository directories: {missing_dirs}")


def verify_sha256sums(
    repo_root: pathlib.Path,
    expected_files: FrozenSet[str] = EXPECTED_TRACKED_FILES,
    bytes_cache: Optional[Dict[str, bytes]] = None,
) -> Dict[str, str]:
    """Verify sorted LF-only SHA256SUMS covering every tracked file except SHA256SUMS."""
    cache = {} if bytes_cache is None else bytes_cache
    raw = read_regular_file_bytes(
        repo_root / "SHA256SUMS", cache=cache, cache_key="SHA256SUMS"
    )
    text = decode_utf8_lf_strict(
        raw, label="SHA256SUMS", allow_tab=False, require_trailing_lf=True
    )
    lines = split_lf_lines(text, require_trailing_lf=True)

    entries: List[Tuple[str, str]] = []
    seen_paths: Set[str] = set()
    for idx, line in enumerate(lines, start=1):
        m = _SHA256_LINE_RE.fullmatch(line)
        if m is None:
            raise ValueError(f"SHA256SUMS line {idx} malformed: {line!r}")
        digest, rel_path = m.group(1), m.group(2)
        if rel_path == "SHA256SUMS":
            raise ValueError("SHA256SUMS must not list itself")
        if rel_path in seen_paths:
            raise ValueError(f"SHA256SUMS duplicate entry: {rel_path!r}")
        seen_paths.add(rel_path)
        entries.append((rel_path, digest))

    listed_order = [p for p, _ in entries]
    if listed_order != sorted(listed_order):
        raise ValueError("SHA256SUMS entries are not strictly sorted")

    if frozenset(seen_paths) != expected_files:
        missing = sorted(expected_files - seen_paths)
        extra = sorted(seen_paths - expected_files)
        raise ValueError(f"SHA256SUMS file set mismatch (missing={missing}, extra={extra})")

    verified: Dict[str, str] = {}
    for rel_path, expected_digest in entries:
        file_bytes = read_regular_file_bytes(
            repo_root / rel_path, cache=cache, cache_key=rel_path
        )
        actual_digest = hashlib.sha256(file_bytes).hexdigest()
        if actual_digest != expected_digest:
            raise ValueError(
                f"SHA256SUMS digest mismatch for {rel_path}: "
                f"expected {expected_digest}, got {actual_digest}"
            )
        verified[rel_path] = actual_digest
    return verified


def verify_immutable_digests(
    repo_root: pathlib.Path,
    bytes_cache: Optional[Dict[str, bytes]] = None,
    pinned_digests: Mapping[str, str] = IMMUTABLE_RELEASE_SHA256,
) -> None:
    """Verify every immutable release file against its pinned SHA-256 digest."""
    cache = {} if bytes_cache is None else bytes_cache
    for rel_path, pinned in sorted(pinned_digests.items()):
        file_bytes = read_regular_file_bytes(
            repo_root / rel_path, cache=cache, cache_key=rel_path
        )
        actual = hashlib.sha256(file_bytes).hexdigest()
        if actual != pinned:
            raise ValueError(
                f"Immutable release file tampered ({rel_path}): "
                f"expected {pinned}, got {actual}"
            )


# ---------------------------------------------------------------------------
# Output Target Preflight, Containment, dir_fd Binding, and Atomic Publication
# ---------------------------------------------------------------------------


def _norm_casefold(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _is_git_component(comp: str) -> bool:
    return _norm_casefold(comp) == ".git"


def _same_path_normalized(a: pathlib.Path, b: pathlib.Path) -> bool:
    sa, sb = str(a), str(b)
    if _norm_casefold(sa) == _norm_casefold(sb):
        return True
    if unicodedata.normalize("NFD", sa).casefold() == unicodedata.normalize("NFD", sb).casefold():
        return True
    try:
        return os.path.samefile(sa, sb)
    except OSError:
        return False


def _path_is_contained_in(candidate: pathlib.Path, root: pathlib.Path) -> bool:
    c_nfc = _norm_casefold(str(candidate)).rstrip("/")
    r_nfc = _norm_casefold(str(root)).rstrip("/")
    if c_nfc == r_nfc or c_nfc.startswith(r_nfc + "/"):
        return True
    c_nfd = unicodedata.normalize("NFD", str(candidate)).casefold().rstrip("/")
    r_nfd = unicodedata.normalize("NFD", str(root)).casefold().rstrip("/")
    if c_nfd == r_nfd or c_nfd.startswith(r_nfd + "/"):
        return True
    cur = candidate
    while True:
        try:
            if os.path.samefile(str(cur), str(root)):
                return True
        except OSError:
            pass
        if cur.parent == cur:
            break
        cur = cur.parent
    return False


def collect_protected_inodes(repo_root: pathlib.Path) -> Set[Tuple[int, int]]:
    """Collect (st_dev, st_ino) for every existing file and directory inside repo_root (incl. .git)."""
    inodes: Set[Tuple[int, int]] = set()
    root_st = _lstat_or_none(str(repo_root))
    if root_st is not None:
        inodes.add((root_st.st_dev, root_st.st_ino))
    for dirpath, dirnames, filenames in os.walk(
        str(repo_root), topdown=True, onerror=_raise_walk_error, followlinks=False
    ):
        cur = pathlib.Path(dirpath)
        for name in list(dirnames) + list(filenames):
            st = _lstat_or_none(str(cur / name))
            if st is not None:
                inodes.add((st.st_dev, st.st_ino))
    return inodes


@dataclass
class BoundOutputTarget:
    """Pre-preflight dir_fd-bound output target for race-free atomic publication."""

    bound_dir_fd: int
    bound_dev_ino: Tuple[int, int]
    bound_dir_path: pathlib.Path
    missing_subdirs: Tuple[str, ...]
    leaf_name: str
    resolved_path: pathlib.Path
    is_canonical: bool

    def close(self) -> None:
        if self.bound_dir_fd >= 0:
            fd = self.bound_dir_fd
            self.bound_dir_fd = -1
            os.close(fd)


def preflight_bind_output_target(
    raw_path: str,
    *,
    repo_root: pathlib.Path,
    canonical_rel_dir: str = "figures",
    canonical_filename: str = "diagnostic.png",
    base_dir: Optional[pathlib.Path] = None,
    allow_missing_parents: bool = True,
) -> BoundOutputTarget:
    """
    Validate raw output path, block in-repo writes (except exact canonical target,
    normalizing mixed-case/Unicode aliases to canonical_filename), block .git/.GIT
    in any ancestor or tail component, and bind deepest existing ancestor dir_fd.
    """
    require_str(raw_path, "raw_path")
    resolved_repo = resolve_posix_path_strict(
        str(repo_root), expect="directory", allow_leading_os_symlinks=True
    )

    # Reject .git / .GIT in any raw component before resolution as well.
    for raw_comp in raw_path.split("/"):
        if raw_comp and _is_git_component(raw_comp):
            raise ValueError(f"Output path targeting .git is forbidden: {raw_path!r}")

    resolved_target = resolve_posix_path_strict(
        raw_path,
        expect="output_file",
        base_dir=base_dir,
        allow_leading_os_symlinks=True,
        allow_missing_parents=allow_missing_parents,
    )

    # Reject .git / .GIT in any resolved ancestor or tail component.
    for comp in resolved_target.parts:
        if comp != "/" and _is_git_component(comp):
            raise ValueError(f"Output path targeting .git is forbidden: {resolved_target}")

    protected_inodes = collect_protected_inodes(resolved_repo)
    canonical_dir = resolved_repo / canonical_rel_dir
    canonical_path = canonical_dir / canonical_filename

    parent_path = resolved_target.parent
    leaf_name = resolved_target.name
    if not leaf_name or leaf_name in (".", "..") or _is_git_component(leaf_name):
        raise ValueError(f"Invalid output filename: {leaf_name!r}")

    is_canonical = _same_path_normalized(parent_path, canonical_dir) and (
        _norm_casefold(leaf_name) == _norm_casefold(canonical_filename)
    )
    if is_canonical:
        parent_path = canonical_dir
        leaf_name = canonical_filename
        resolved_target = canonical_path

    # Walk from '/' down to the deepest existing ancestor of parent_path using dir_fd.
    parent_parts = [p for p in parent_path.parts if p != "/"]
    dir_open_flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    cur_fd = os.open("/", os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0))
    cur_st = os.fstat(cur_fd)
    cur_path = pathlib.Path("/")
    touched_repo_inode = (cur_st.st_dev, cur_st.st_ino) in protected_inodes
    missing_subdirs: List[str] = []

    try:
        idx = 0
        while idx < len(parent_parts):
            comp = parent_parts[idx]
            if _is_git_component(comp):
                raise ValueError(f"Output ancestor targeting .git is forbidden: {resolved_target}")
            try:
                lst = os.lstat(comp, dir_fd=cur_fd)
            except FileNotFoundError:
                if not allow_missing_parents:
                    raise ValueError(f"Missing output parent directory: {cur_path / comp}")
                missing_subdirs = parent_parts[idx:]
                break
            except OSError as exc:
                raise ValueError(f"Cannot inspect ancestor {cur_path / comp}: {exc}") from exc

            if stat.S_ISLNK(lst.st_mode):
                raise ValueError(f"Symlink ancestor rejected: {cur_path / comp}")
            if not stat.S_ISDIR(lst.st_mode):
                raise ValueError(f"Non-directory ancestor rejected: {cur_path / comp}")

            next_fd = os.open(comp, dir_open_flags, dir_fd=cur_fd)
            try:
                fst = os.fstat(next_fd)
                if not stat.S_ISDIR(fst.st_mode) or (fst.st_dev, fst.st_ino) != (
                    lst.st_dev,
                    lst.st_ino,
                ):
                    raise ValueError(f"Directory identity changed during bind: {cur_path / comp}")
            except Exception:
                os.close(next_fd)
                raise

            os.close(cur_fd)
            cur_fd = next_fd
            cur_st = fst
            cur_path = cur_path / comp
            if (cur_st.st_dev, cur_st.st_ino) in protected_inodes:
                touched_repo_inode = True
            idx += 1

        for sub in missing_subdirs:
            if not sub or sub in (".", "..") or _is_git_component(sub):
                raise ValueError(f"Invalid output subdirectory name: {sub!r}")

        # Inspect existing leaf target via bound dir_fd if no missing subdirs.
        if not missing_subdirs:
            try:
                leaf_st = os.lstat(leaf_name, dir_fd=cur_fd)
            except FileNotFoundError:
                leaf_st = None
            except OSError as exc:
                raise ValueError(f"Cannot inspect output target: {exc}") from exc

            if leaf_st is not None:
                if stat.S_ISLNK(leaf_st.st_mode):
                    raise ValueError(f"Refusing to write through symlink: {resolved_target}")
                if not stat.S_ISREG(leaf_st.st_mode):
                    raise ValueError(
                        f"Output target exists and is not a regular file: {resolved_target}"
                    )
                if (leaf_st.st_dev, leaf_st.st_ino) in protected_inodes:
                    touched_repo_inode = True

        # Enforce repository containment policy.
        inside_repo = touched_repo_inode or _path_is_contained_in(resolved_target, resolved_repo)
        if inside_repo and not is_canonical:
            raise ValueError(
                f"Refusing to write inside repository outside canonical {canonical_rel_dir}/{canonical_filename}: "
                f"{resolved_target}"
            )
        if is_canonical and missing_subdirs:
            raise ValueError(f"Canonical directory missing: {canonical_dir}")

        return BoundOutputTarget(
            bound_dir_fd=cur_fd,
            bound_dev_ino=(cur_st.st_dev, cur_st.st_ino),
            bound_dir_path=cur_path,
            missing_subdirs=tuple(missing_subdirs),
            leaf_name=leaf_name,
            resolved_path=resolved_target,
            is_canonical=is_canonical,
        )
    except Exception:
        os.close(cur_fd)
        raise


def publish_bytes_atomic(bound: BoundOutputTarget, payload: bytes) -> pathlib.Path:
    """Publish payload atomically relative to bound dir_fd using O_EXCL + os.replace."""
    if type(payload) is not bytes:
        raise ValueError(f"payload must be bytes, got {type(payload).__name__}")
    if bound.bound_dir_fd < 0:
        raise ValueError("BoundOutputTarget descriptor is already closed")

    cur_fd = bound.bound_dir_fd
    bound.bound_dir_fd = -1
    dir_open_flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    tmp_name: Optional[str] = None
    try:
        fst = os.fstat(cur_fd)
        if not stat.S_ISDIR(fst.st_mode) or (fst.st_dev, fst.st_ino) != bound.bound_dev_ino:
            raise ValueError("Bound ancestor directory identity changed before publish")

        for sub in bound.missing_subdirs:
            if _is_git_component(sub):
                raise ValueError(f"Refusing to create .git directory: {sub!r}")
            try:
                os.mkdir(sub, 0o755, dir_fd=cur_fd)
            except FileExistsError:
                pass
            lst = os.lstat(sub, dir_fd=cur_fd)
            if stat.S_ISLNK(lst.st_mode) or not stat.S_ISDIR(lst.st_mode):
                raise ValueError(f"Output subdirectory is not a real directory: {sub!r}")
            next_fd = os.open(sub, dir_open_flags, dir_fd=cur_fd)
            try:
                nfst = os.fstat(next_fd)
                if not stat.S_ISDIR(nfst.st_mode) or (nfst.st_dev, nfst.st_ino) != (
                    lst.st_dev,
                    lst.st_ino,
                ):
                    raise ValueError(f"Output subdirectory identity changed: {sub!r}")
            except Exception:
                os.close(next_fd)
                raise
            os.close(cur_fd)
            cur_fd = next_fd

        # Final leaf check prior to atomic replace.
        try:
            leaf_st = os.lstat(bound.leaf_name, dir_fd=cur_fd)
        except FileNotFoundError:
            leaf_st = None
        if leaf_st is not None:
            if stat.S_ISLNK(leaf_st.st_mode) or not stat.S_ISREG(leaf_st.st_mode):
                raise ValueError(
                    f"Output target is a symlink or non-regular file: {bound.resolved_path}"
                )

        tmp_flags = (
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_CLOEXEC", 0)
        )
        tmp_fd = -1
        for _ in range(16):
            candidate = f".tmp_publish_{os.getpid()}_{secrets.token_hex(8)}"
            try:
                tmp_fd = os.open(candidate, tmp_flags, 0o644, dir_fd=cur_fd)
                tmp_name = candidate
                break
            except FileExistsError:
                continue
        if tmp_fd < 0 or tmp_name is None:
            raise ValueError("Unable to allocate unique temporary file for atomic publish")

        try:
            view = memoryview(payload)
            written = 0
            while written < len(payload):
                n = os.write(tmp_fd, view[written:])
                if n <= 0:
                    raise ValueError("Short write while publishing output file")
                written += n
            os.fsync(tmp_fd)
        finally:
            os.close(tmp_fd)

        os.replace(tmp_name, bound.leaf_name, src_dir_fd=cur_fd, dst_dir_fd=cur_fd)
        tmp_name = None
        return bound.resolved_path
    finally:
        if tmp_name is not None:
            try:
                os.unlink(tmp_name, dir_fd=cur_fd)
            except OSError:
                pass
        os.close(cur_fd)
