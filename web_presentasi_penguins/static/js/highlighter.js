/**
 * Lightweight 100% Offline Python Syntax Highlighter.
 * Zero external dependencies / CDN.
 */
(function (global) {
  "use strict";

  const KEYWORDS = new Set([
    "def", "return", "for", "in", "if", "else", "elif", "import", "from",
    "as", "and", "or", "not", "True", "False", "None", "with", "try", "except",
    "raise", "class", "pass", "break", "continue", "lambda", "is"
  ]);

  const BUILTINS = new Set([
    "int", "float", "str", "bool", "dict", "list", "len", "range", "sum",
    "abs", "round", "min", "max", "StandardScaler", "MinMaxScaler", "PCA",
    "pdist", "linkage", "fcluster", "cophenet", "is_monotonic",
    "silhouette_score", "davies_bouldin_score", "adjusted_rand_score"
  ]);

  function escapeHtml(text) {
    return text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function highlightLine(line) {
    const tokenRegex =
      /(#.*$)|("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_][A-Za-z0-9_]*\b)/g;

    let out = "";
    let lastIdx = 0;
    let prevWord = "";
    let match;

    while ((match = tokenRegex.exec(line)) !== null) {
      if (match.index > lastIdx) {
        out += escapeHtml(line.slice(lastIdx, match.index));
      }
      const [full, comment, str, num, ident] = match;
      if (comment) {
        out += `<span class="py-com">${escapeHtml(comment)}</span>`;
      } else if (str) {
        out += `<span class="py-str">${escapeHtml(str)}</span>`;
      } else if (num) {
        out += `<span class="py-num">${escapeHtml(num)}</span>`;
      } else if (ident) {
        if (prevWord === "def") {
          out += `<span class="py-def">${escapeHtml(ident)}</span>`;
        } else if (KEYWORDS.has(ident)) {
          out += `<span class="py-kw">${escapeHtml(ident)}</span>`;
        } else if (BUILTINS.has(ident)) {
          out += `<span class="py-fn">${escapeHtml(ident)}</span>`;
        } else {
          out += escapeHtml(ident);
        }
        prevWord = ident;
      }
      lastIdx = tokenRegex.lastIndex;
    }

    if (lastIdx < line.length) {
      out += escapeHtml(line.slice(lastIdx));
    }
    return out || "&nbsp;";
  }

  function highlightPython(code, highlightLineNumbers) {
    const hlSet = new Set(highlightLineNumbers || []);
    const lines = code.replace(/\r\n/g, "\n").split("\n");
    return lines
      .map((line, idx) => {
        const cls = hlSet.has(idx + 1) ? "code-line hl-line" : "code-line";
        return `<span class="${cls}">${highlightLine(line)}</span>`;
      })
      .join("");
  }

  global.PyHighlighter = { highlightPython };
})(window);
