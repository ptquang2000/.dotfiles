# Math notation rules

This harness cannot reliably render math source in chat. The terminal TUI
shows raw source. KaTeX-based clients only parse `$...$` / `$$...$$`. Use the
rules for the output context.

## Chat answers

1. **Default to Unicode plain-text math.** Use symbols like `α β γ π Σ ∫ √ ≤
   ≥ ≠ ≈ → ∞` with ASCII operators (` + - * / = ^ _ `). Do not use LaTeX
   commands. Example: `x = (α² + b²) / 2` instead of
   `x = \frac{\alpha^2 + b^2}{2}`. Keep expressions short enough to stay
   readable in a terminal.

2. **Use LaTeX only when the user asks for it.** Write LaTeX as:
   - inline: `$x^2 + y^2$`
   - display: `$$x_{n+1} = x_n^2$$` on its own line, blank line around it
   - **Never** use `\(...\)`, `\[...\]`, or `\begin{aligned}`/`\end{aligned}`
     in chat. Those delimiters do not render and leak as raw source.

3. **Prefer words or code in dense output.** In long explanations, tables, or
   code comments, spell the math out or give a small Python/NumPy snippet.

## Typst documents (.typ)

4. **Write Typst math syntax in `.typ` files.** Do not use LaTeX commands.
   - inline: `$x^2 + y^2$`
   - display: `$ x_(n+1) = x_n^2 $` on its own line, blank line around it
   - multiple lines: put every line inside one `$ ... $` block. Use `&` to
     align columns and `\` for a line break.
   - Use Typst symbol names such as `alpha`, `pi`, `sum`, `sqrt`, `RR`, `NN`.
     Do not use `\alpha`, `\sum`, or `\frac`. Example:
     `$ x = (alpha^2 + b^2) / 2 $`.

5. **Keep one formula consistent across contexts.** Write the Unicode form in
   chat. Write the Typst form in the `.typ` file. Do not put LaTeX in a `.typ`
   file. Do not put Typst source in chat math.

6. **Check Typst formulas before you send the result.** Run `typst compile`
   for a single PDF. Use `typst watch` for live updates.
