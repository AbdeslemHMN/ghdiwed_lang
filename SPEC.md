# `ghdiwd` Language Specification

**Version:** 1.0  
**File Extension:** `.ghdiwd`

`ghdiwd` is a small, dynamically typed, imperative programming language inspired by Rayan's catchphrase `"ghad"`.

---

## 1. Lexical Structure

- **Encoding:** UTF-8.
- **Whitespace:** Spaces (` `) and tabs (`\t`) separate tokens and are otherwise ignored.
- **Line Endings:** Newlines (`\n` or `\r\n`) terminate statements and block headers. Blank lines are ignored.
- **Comments:** Single-line comments begin with `//` and extend to the end of the line. Comments are ignored by the parser.
- **Identifiers:** Start with an ASCII letter (`a`–`z`, `A`–`Z`) or underscore (`_`), followed by zero or more ASCII letters, digits (`0`–`9`), or underscores. Identifiers are case-sensitive and cannot match a reserved keyword.
- **Reserved Keywords:**
  `ya`, `rayan`, `ghad`, `ghad?`, `wela`, `dir_ghad`, `ghdiwd`, `khlas`, `les`, `creux`, `true`, `false`

---

## 2. Program Structure

Every `ghdiwd` program must begin with `ya rayan` and end with `khlas ghdiwd`. Only blank lines and comments may appear before `ya rayan` or after `khlas ghdiwd`.

```text
ya rayan
  // statements
khlas ghdiwd
```

---

## 3. Data Types

`ghdiwd` has three primitive data types:

| Type      | Description                                   | Literal Examples               |
|-----------|-----------------------------------------------|--------------------------------|
| `int`     | 64-bit signed integer                         | `0`, `42`, `-7`                |
| `string`  | Double-quoted UTF-8 text (`\"`, `\\`, `\n`, `\t`) | `"hello"`, `"line1\nline2"`    |
| `bool`    | Boolean truth value                           | `true`, `false`                |

No implicit type coercion is performed between types.

---

## 4. Statements

### 4.1 Variables

```text
rayan <identifier> ghad <expression>
```

Evaluates `<expression>` and binds the resulting value to `<identifier>`. If `<identifier>` does not yet exist, it is declared; if it already exists in scope, its value is updated. Variables are dynamically typed and may be reassigned to a value of any type.

### 4.2 Output

```text
ghdiwd <expression>
```

Evaluates `<expression>` and writes its string representation followed by a newline (`\n`) to standard output:
- `int`: base-10 representation (e.g., `42`, `-3`).
- `string`: the unquoted string contents.
- `bool`: `true` or `false`.

### 4.3 Conditionals

```text
ghad? <condition>
  <statements>
khlas
```

With an optional `wela` (`else`) branch:

```text
ghad? <condition>
  <statements>
wela
  <statements>
khlas
```

`<condition>` must evaluate to a `bool`. If `true`, the first block executes; if `false`, the `wela` block executes if present.

### 4.4 Loops

```text
dir_ghad <condition>
  <statements>
khlas
```

Evaluates `<condition>` before each iteration. `<condition>` must evaluate to a `bool`. While `true`, the loop body executes repeatedly; when `false`, execution continues after `khlas`.

### 4.5 No-Op (`les creux`)

```text
les creux
```

Performs no operation and advances execution to the next statement. Useful as an explicit placeholder inside empty `ghad?`, `wela`, or `dir_ghad` blocks.

---

## 5. Expressions & Operator Precedence

Listed from **highest** to **lowest** precedence:

| Precedence | Operators          | Associativity | Operand Types                   | Result Type |
|------------|--------------------|---------------|---------------------------------|-------------|
| 1          | `( expr )`         | —             | any                             | same        |
| 2          | `-` (unary), `!`   | Right         | `int` (`-`), `bool` (`!`)       | `int`, `bool` |
| 3          | `*`, `/`, `%`      | Left          | `int`, `int`                    | `int`       |
| 4          | `+`, `-`           | Left          | `int`+`int`, `string`+`string` (`+` only), `int`-`int` | `int` or `string` |
| 5          | `<`, `<=`, `>`, `>=` | Left        | `int`, `int`                    | `bool`      |
| 6          | `==`, `!=`         | Left          | any two values of the same type | `bool`      |
| 7          | `&&`               | Left          | `bool`, `bool` (short-circuit)  | `bool`      |
| 8          | `\|\|`             | Left          | `bool`, `bool` (short-circuit)  | `bool`      |

- Integer division (`/`) truncates toward zero.
- Division or modulo (`%`) by `0` is a runtime error.

---

## 6. Error Format

All lexical, syntax, and runtime errors **must** begin with the exact prefix `GHAD ERROR:` and terminate execution with a non-zero exit code.

```text
GHAD ERROR: [Line <line>] <message>
```

The `[Line <line>]` tag is optional when a line number is unavailable, but the `GHAD ERROR:` prefix is mandatory.

### Standard Error Conditions

- **Syntax Errors:** Missing `ya rayan` or `khlas ghdiwd`, unexpected token, unclosed string literal, unclosed `ghad?` or `dir_ghad` block.
- **Runtime Errors:** Undefined variable reference, type mismatch in an operator, non-boolean condition in `ghad?` or `dir_ghad`, division or modulo by zero.

Example:
```text
GHAD ERROR: [Line 4] Division by zero
```

---

## 7. Formal Grammar (EBNF)

In the grammar below, `NEWLINE` represents one or more line terminators (with optional comments and blank lines), and `EOF` represents end of input.

```ebnf
program        = { NEWLINE } , "ya" , "rayan" , NEWLINE ,
                 stmt_list ,
                 "khlas" , "ghdiwd" , { NEWLINE } , EOF ;

stmt_list      = { statement } ;

statement      = var_stmt
               | output_stmt
               | if_stmt
               | loop_stmt
               | noop_stmt ;

var_stmt       = "rayan" , IDENTIFIER , "ghad" , expression , NEWLINE ;

output_stmt    = "ghdiwd" , expression , NEWLINE ;

if_stmt        = "ghad?" , expression , NEWLINE ,
                 stmt_list ,
                 [ "wela" , NEWLINE , stmt_list ] ,
                 "khlas" , NEWLINE ;

loop_stmt      = "dir_ghad" , expression , NEWLINE ,
                 stmt_list ,
                 "khlas" , NEWLINE ;

noop_stmt      = "les" , "creux" , NEWLINE ;

expression     = logic_or ;
logic_or       = logic_and , { "||" , logic_and } ;
logic_and      = equality , { "&&" , equality } ;
equality       = comparison , { ( "==" | "!=" ) , comparison } ;
comparison     = term , { ( "<" | "<=" | ">" | ">=" ) , term } ;
term           = factor , { ( "+" | "-" ) , factor } ;
factor         = unary , { ( "*" | "/" | "%" ) , unary } ;
unary          = ( "-" | "!" ) , unary
               | primary ;

primary        = INT_LITERAL
               | STRING_LITERAL
               | BOOL_LITERAL
               | IDENTIFIER
               | "(" , expression , ")" ;

INT_LITERAL    = digit , { digit } ;
STRING_LITERAL = '"' , { string_char | escape_seq } , '"' ;
BOOL_LITERAL   = "true" | "false" ;
IDENTIFIER     = ( letter | "_" ) , { letter | digit | "_" } ;

escape_seq     = "\\" , ( '"' | "\\" | "n" | "t" ) ;
string_char    = ? any UTF-8 character except '"', '\', and newline ? ;
letter         = "a".."z" | "A".."Z" ;
digit          = "0".."9" ;
comment        = "//" , { ? any character except newline ? } ;
```

---

## 8. Example Programs

### 8.1 Hello World

```text
// Hello World in ghdiwd
ya rayan
  ghdiwd "Hello, world!"
khlas ghdiwd
```

### 8.2 Counting Loop (1 to 5)

```text
// Print numbers 1 through 5
ya rayan
  rayan i ghad 1
  dir_ghad i <= 5
    ghdiwd i
    rayan i ghad i + 1
  khlas
khlas ghdiwd
```

### 8.3 FizzBuzz (1 to 100)

```text
// FizzBuzz from 1 to 100
ya rayan
  rayan n ghad 1
  dir_ghad n <= 100
    ghad? n % 15 == 0
      ghdiwd "FizzBuzz"
    wela
      ghad? n % 3 == 0
        ghdiwd "Fizz"
      wela
        ghad? n % 5 == 0
          ghdiwd "Buzz"
        wela
          ghdiwd n
        khlas
      khlas
    khlas
    rayan n ghad n + 1
  khlas
khlas ghdiwd
```
