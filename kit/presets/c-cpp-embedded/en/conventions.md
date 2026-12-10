## Comment Templates

Code comments are mandatory; comments are the most direct documentation of the code and should be as detailed as possible.

Required comments:

1. Functions
2. Global variables
3. Classes and class members (including public fields)
4. Key operation statements

Note: When code changes, comments must be updated together with it.

Function comments (Doxygen comment format):

```
/**
* @brief    <function description>
* @param    <parameter 1>        <parameter 1 description>
* @param    <parameter 2>        <parameter 2 description>
* @return   <return type>     <return description> (optional; omit when there is no return value)
* @note     <usage notes (optional)>
* @example  <example (optional)>
* @author   <author> (<email>)
* @date     <last updated>
*/
```

File header comments:

```
/**
 * @file     file name
 * @brief    function description
 * @author   <author> (<email>)
 * @version  <version>
 * @date     <created date>
 *
 * @copyright Copyright (c) <created date>  <company name>
 *
 * @par Change log:
 * <table>
 * <tr><th>Date       <th>Version    <th>Author    <th>Description
 * <tr><td><created date> <td><version>  <td><author>  <td>Created
 * </table>
 *
 * @note     <usage notes (optional)>
 * @example  <example (optional)>
 */
```

Global variable comments:

```
static int a1  = 0; // Short variable names: comment after them
static int a2  = 0; // Short variable names: comment after them
static int a3  = 0; // Short variable names: comment after them

// Long variable names: comment on the line above
static int a1_2_2_2_2_2_2_2_2_2_2_2  = 0;
// Long variable names: comment on the line above
static int a1_2_2_2_2_2_2_2_2_2_2_2  = 0;
```

Class / struct comments:

```
/**
* @brief    <class description>
* @note     <usage notes (optional)>
* @example  <example (optional)>
* @author   <author> (<email>)
* @date     <last updated>
*/
class Node {
    int a; // Short variable names: comment after them
    int b; // Short variable names: comment after them

    // Long variable names: comment on the line above
    int a1_2_2_2_2_2_2_2_2_2_2_2;

    <see function comments>
    void func(void) {}
}
```

Please continue to write comments strictly according to the templates above.

## Code Formatting

When modifying or adding code, use the `clang-format` tool to format code files according to the project directory's `.clang-format`.

Note: For the SDK and some third-party libraries, if a library contains its own `.clang-format`, use the one inside that library; if it does not, do not use `clang-format` on it.

## git Commit Format

1. Conditions for triggering a commit: it must be allowed by the user, or the user actively exits; automatic commits are prohibited.
2. When the content to commit is large, commit it in batches.
3. Commit message format:

- [M:<module/task>]Modify module code and related content
- [U:<module/task>]Update documents and comments; not code-related
- [D:<module/task>]Delete
- [A:<module/task>]Add/new
- [S:<module/task>]Temporary storage
- [R:<version>]Build release
- [E:<BUG/ERROR>]Commit bug or error related information

Where ':<module/task>' is optional.

## Version and Update Notes

After each code modification, update the last digit of the `APP_VERSION` version number in `<version file>`, then add an `Update Notes` section in `<update notes file>` describing the contents of this change.

Notes:

- The version may be updated only once within a single git commit.
- The version number may only be updated when application code has been modified; if only documents and test examples were updated without changing project code or configuration, the version number must not be updated.
- Confirm with the user before updating the version number.
