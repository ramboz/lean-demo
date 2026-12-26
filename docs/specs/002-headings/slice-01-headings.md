---
status: done
tests: acceptance/test_002_01.py
---

# 002-01: Links to headings are checked

The part of a link after `#` names a heading of the file it points to, or of its own file if there is nothing before the `#`.

## Acceptance Criteria

1. `[i](guide.md#install)` needs a heading with the anchor `install` in `guide.md`, and `[i](#install)` one in its own file. If there is none, the line is
   `index.md:3: guide.md#install: no such heading`, and the exit code is 1. If `guide.md` isn't there, it is `no such file`, as today.
2. A heading is a line with one to six `#` and then a space, with at most three spaces before it. `#install` and `####### Install` are none, and neither is
   a line in a block of code between fences, such as a comment in a shell script.
3. The anchor is the heading's text as a reader sees it, in lower case, without all that isn't a letter, a digit, a space, `-` or `_`, and with a `-` for
   each space:

   | Heading | Anchor |
   |---|---|
   | `## Getting started` | `getting-started` |
   | `# What's new?` | `whats-new` |
   | `### Set-up & tools` | `set-up--tools` |
   | `## Install ##` | `install` |
   | `## Über uns` | `über-uns` |
   | ``## The `max_size` option`` | `the-max_size-option` |
   | `## See [the **guide**](guide.md)` | `see-the-guide` |

4. The part after `#` may be encoded: `#%C3%BCber-uns` is `#über-uns`. Apart from that it has to be the anchor exactly: `#Install` is broken for `## Install`.
5. `#` with nothing after it, and `#top`, are always fine. For a folder or a file that isn't Markdown, as in `tool.py#L10`, only the file or folder has to be there.

## Notes

- Anchors are made in `mdlinks/headings.py`; 002-02 adds to `anchors()`, which returns a set and so doesn't number repeated headings yet.
- `without_fences` now also knows fences that open on the line of a list item or in a quote. One indented by four spaces or more on a line of its own, later in a list
  item, is still not seen; this was so before. Its lines can't be headings, but links in it are reported.
- A comment that starts a line and goes on over several hides its headings. Its links are still checked, as before.
- The review's finding on emoji codes was not followed: `## :rocket: Features` still gives `rocket-features`. As far as the builder knows, GitHub makes the
  anchor from the code's name, so `#rocket-features` is the link that works there, and `#-features` is what a typed 🚀 gives. The spec asks for GitHub's anchors.
  This could not be checked against GitHub from the sandbox, and criterion 3 ("as a reader sees it") can be read the other way: the owner settles it.
- Nobody has reviewed the correction of the comments here; servo's review is still to come.
