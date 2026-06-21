# Publishing Terminal Poker

The package is fully configured for distribution. Here's how to get it out
everywhere.

## 1. Build the artifacts

```bash
pip install build twine
python -m build          # creates dist/*.whl and dist/*.tar.gz
twine check dist/*       # validates metadata
```

## 2. PyPI (the main one)

Test it on TestPyPI first:

```bash
twine upload --repository testpypi dist/*
pip install --index-url https://test.pypi.org/simple/ terminalpoker
```

Then publish for real:

```bash
twine upload dist/*
```

After that, anyone can:

```bash
pip install terminalpoker
terminalpoker
```

> Tip: create a PyPI API token (Account settings → API tokens) and put it in
> `~/.pypirc`, or use `twine upload -u __token__ -p pypi-XXXX dist/*`.

## 3. pipx (recommended install method for CLI tools)

Once on PyPI it works automatically:

```bash
pipx install terminalpoker
```

Mention this in your README — pipx installs the command in an isolated env and
puts it on `PATH`, which is exactly what users want for a terminal game.

## 4. GitHub (source + releases)

```bash
git init && git add . && git commit -m "Terminal Poker v0.1.0"
git branch -M main
git remote add origin https://github.com/anthonykobzar/terminalpoker.git
git push -u origin main
gh release create v0.1.0 dist/* --title "v0.1.0" --notes "First release"
```

### Automated PyPI releases via GitHub Actions

Add `.github/workflows/publish.yml` using PyPI's **trusted publishing** (no
tokens needed): configure the publisher at pypi.org → your project → Publishing,
then on each tagged release the workflow builds and uploads automatically.

## 5. Homebrew (optional, macOS/Linux)

After the PyPI release, you can offer a tap:

```ruby
# Formula/terminalpoker.rb in homebrew-<you>/homebrew-tap
class Terminalpoker < Formula
  include Language::Python::Virtualenv
  desc "Play Texas Hold'em poker in your terminal"
  homepage "https://github.com/anthonykobzar/terminalpoker"
  url "https://files.pythonhosted.org/.../terminalpoker-0.1.0.tar.gz"
  sha256 "<sha from the sdist>"
  depends_on "python@3.12"
  def install; virtualenv_install_with_resources; end
end
```

Users then run `brew install anthonykobzar/tap/terminalpoker`.

## Version bumps

Update the version in **two** places (`pyproject.toml` and
`terminalpoker/__init__.py`), rebuild, and re-upload. PyPI rejects re-uploading
an existing version, so always bump first.
