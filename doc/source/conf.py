from datetime import datetime
from glob import glob
import os
import shutil
import sys
from pathlib import Path
import subprocess

from ansys_sphinx_theme import (
    ansys_favicon,
    ansys_logo_white,
    ansys_logo_white_cropped,
    get_version_match,
    latex,
    pyansys_logo_dark_mode,
    pyansys_logo_light_mode,
    watermark,
)
from docutils import nodes
from docutils.parsers.rst import Directive
import numpy as np
import pyvista
from pyvista.plotting.utilities.sphinx_gallery import DynamicScraper

from ansys.dpf.core import __version__, server, server_factory
from packaging.version import Version as PkgVersion

from ansys.dpf.core.examples import get_example_required_minimum_dpf_version

# Make sphinx_utilities modules importable
sys.path.append(os.path.join(os.path.dirname(__file__), "../sphinx_utilities"))
from version_filtering import get_tutorial_version_requirements

# Manage errors
pyvista.set_error_output_file("errors.txt")
# Ensure that offscreen rendering is used for docs generation
pyvista.OFF_SCREEN = True
# Preferred plotting style for documentation
# pyvista.set_plot_theme('document')
pyvista.global_theme.window_size = np.array([1024, 768]) * 2
# Save figures in specified directory
pyvista.FIGURE_PATH = os.path.join(os.path.abspath("./images/"), "auto-generated/")
if not os.path.exists(pyvista.FIGURE_PATH):
    os.makedirs(pyvista.FIGURE_PATH)

pyvista.BUILDING_GALLERY = True

pyvista.global_theme.lighting = False


# -- Project information -----------------------------------------------------

project = "PyDPF-Core"
copyright = f"(c) {datetime.now().year} ANSYS, Inc. All rights reserved"
author = "ANSYS Inc."
cname = os.getenv("DOCUMENTATION_CNAME", "dpf.docs.pyansys.com")

# The short X.Y version
version = __version__

# The full version, including alpha/beta/rc tags
release = __version__

# -- Rename files to be ignored with the ignored pattern ---------------------

# Get the DPF server version
server_instance = server.start_local_server(
    as_global=False,
    config=server_factory.AvailableServerConfigs.GrpcServer,
)
server_version = server_instance.version
server.shutdown_all_session_servers()
print("".rjust(40, '*'))
print(f"Doc built for DPF server version {server_version} at:\n{server_instance.ansys_path}")
print("".rjust(40, '*'))

# Build ignore pattern
ignored_pattern = r"(ignore"
gallery_files = [
    (example, get_example_required_minimum_dpf_version)
    for example in glob(r"../sphinx_gallery_examples/**/*.py")
] + [
    (tutorial, get_tutorial_version_requirements)
    for tutorial in glob(r"../sphinx_gallery_tutorials/**/*.py")
]
for gallery_file, get_minimum_version in sorted(gallery_files):
    minimum_version_str = get_minimum_version(gallery_file)
    if PkgVersion(server_version) < PkgVersion(minimum_version_str):
        gallery_file_name = gallery_file.split(os.path.sep)[-1]
        print(f"Example/tutorial {gallery_file_name} skipped as it requires DPF {minimum_version_str}.")
        ignored_pattern += f"|{gallery_file_name}"
ignored_pattern += "|11-server_types.py"
ignored_pattern += "|06-distributed_stress_averaging.py"
ignored_pattern += r")"

exclude_patterns = []
for tutorial_file in glob(str(Path("tutorials")/"**"/"*.rst")):
    if Path(tutorial_file).name == "index.rst":
        continue
    minimum_version_str = get_tutorial_version_requirements(tutorial_file)
    if PkgVersion(server_version) < PkgVersion(minimum_version_str):
        print(f"Tutorial {Path(tutorial_file).name} skipped as it requires DPF {minimum_version_str}.")
        exclude_patterns.append(tutorial_file.replace("\\", "/"))

if os.environ.get("BUILD_API", "true") != "true":
    exclude_patterns.append("api/**")
    print("BUILD_API=false: skipping api/ source tree.")

if os.environ.get("BUILD_TUTORIALS", "true") != "true":
    print("BUILD_TUTORIALS=false: skipping tutorial content files.")

# Autoapi ignore pattern
autoapi_ignore_list = [
    "*/log.py",
    "*/help.py",
    "*/mapping_types.py",
    "*/ipconfig.py",
    "*/field_base.py",
    "*/cache.py",
    "*/misc.py",
    "*/check_version.py",
    "*/operators/build.py",
    "*/operators/build_homogeneity.py",
    "*/operators/specification.py",
    "*/examples/python_plugins/*",
    "*/examples/examples.py",
    "*/gate/*",
    "*/gatebin/*",
    "*/grpc/*",
]

# -- General configuration ---------------------------------------------------

# If your documentation needs a minimal Sphinx version, state it here.
#
# needs_sphinx = '1.0'

# Add any Sphinx extension module names here, as strings. They can be
# extensions coming with Sphinx (named 'sphinx.ext.*') or your custom
# ones.
extensions = [
    "enum_tools.autoenum",
    "sphinx.ext.autosectionlabel",
    "sphinx.ext.graphviz",
    "sphinx.ext.intersphinx",
    "sphinx.ext.napoleon",
    "sphinx.ext.todo",
    "sphinx_copybutton",
    "sphinx_design",
    "sphinx_jinja",
    'sphinx_reredirects',
    'pyvista.ext.viewer_directive',
]

redirects = {
     "user_guide/getting_started_with_dpf_server": "../getting_started/dpf_server.html",
     "concepts/index": "../user_guide/index.html#concepts",
     "contributing": "getting_started/contributing.html"
}

typehints_defaults = "comma"
typehints_use_signature = True
simplify_optional_unions = False
autosectionlabel_prefix_document = True
# Intersphinx mapping
intersphinx_mapping = {
    "pyvista": ("https://docs.pyvista.org/", None),
}

autosummary_generate = False

autodoc_mock_imports = ["ansys.dpf.core.examples.python_plugins"]

# Add any paths that contain templates here, relative to this directory.
# templates_path = ['_templates']

# The suffix(es) of source filenames.
# You can specify multiple suffix as a list of string:
#
# source_suffix = ['.rst', '.md']
source_suffix = ".rst"

# The master toctree document.
master_doc = "index"

# The language for content autogenerated by Sphinx. Refer to documentation
# for a list of supported languages.
#
# This is also used if you do content translation via gettext catalogs.
# Usually you set "language" from the command line for these cases.
language = "en"

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
# This pattern also affects html_static_path and html_extra_path.
exclude_patterns.extend(["links_and_refs.rst"])

# make rst_epilog a variable, so you can add other epilog parts to it
rst_epilog = ""

# Read links and targets from file
with open("links_and_refs.rst") as f:
    rst_epilog += f.read()

# The name of the Pygments (syntax highlighting) style to use.
pygments_style = None


# -- Sphinx Gallery Options

# Absolute path to the directory containing conf.py, used to resolve
# gallery sub-section paths which sphinx-gallery passes relative to srcdir.
def _read_order(filepath):
    """Return the integer declared by ``# _order: N`` in the first 30 lines, or inf.

    To set the order of a tutorial within its section, add ``# _order: N``
    just before the module docstring (right after the copyright block).
    Subsection ordering is controlled by the toctree in
    ``doc/sphinx_gallery_tutorials/index.rst``.
    """
    import re
    _patt = re.compile(r"_order:\s*(\d+)")
    try:
        with open(filepath, encoding="utf-8") as fh:
            for _ in range(30):
                line = fh.readline()
                if not line:
                    break
                m = _patt.search(line)
                if m:
                    return int(m.group(1))
    except OSError:
        pass
    return float("inf")

class _TutorialFileOrder:
    """For sphinx_gallery_conf['within_subsection_order']: reads ``# _order: N``
    from each .py tutorial file."""

    def __init__(self, src_dir):
        self._src_dir = Path(src_dir)

    def __call__(self, filename):
        return _read_order(self._src_dir / filename)

def _copy_labels_images(app, exception):
    """Override sphinx-gallery images for 03-labels.py example.

    The images captured during CI run do not show the labels as expected,
    and the behavior is not reproducible locally. This hook replaces whatever
    sphinx-gallery generated during the CI run.
    """
    _LABELS_IMAGES_SRC = Path(__file__).parent / "images" / "plotting"
    _LABELS_IMAGES_PATTERN = "sphx_glr_03-labels"
    if exception:
        return
    target_dir = Path(app.outdir) / "_images"
    if not target_dir.exists():
        return
    for src in _LABELS_IMAGES_SRC.glob(f"{_LABELS_IMAGES_PATTERN}*"):
        dst = target_dir / src.name
        shutil.copy2(src, dst)

sphinx_gallery_conf = {
    # convert rst to md for ipynb
    "pypandoc": True,
    # copy index.rst files provided by the user into the gallery output
    "copyfile_regex": r"index\.rst",
    # path to your examples scripts
    "examples_dirs": ["../sphinx_gallery_examples", "../sphinx_gallery_tutorials"],
    # abort build at first example error
    'abort_on_example_error': True,
    # path where to save gallery generated examples
    "gallery_dirs": ["examples", "tutorials"],
    # Pattern to search for example files
    "filename_pattern": r"\.py",
    # Pattern to search for example files to be ignored
    "ignore_pattern": ignored_pattern,
    # Remove the "Download all examples" button from the top level gallery
    "download_all_examples": False,
    # Order subsections and files within subsections explicitly
    "within_subsection_order": _TutorialFileOrder,
    # directory where function granular galleries are stored
    "backreferences_dir": None,
    "image_scrapers": (DynamicScraper(), "matplotlib"),
    # 'first_notebook_cell': ("%matplotlib inline\n"
    #                         "from pyvista import set_plot_theme\n"
    #                         "set_plot_theme('document')"),
    "reset_modules_order": 'both',
    "reset_modules": ("reset_servers.reset_servers",),
}


# -- Options for HTML output -------------------------------------------------
html_short_title = html_title = "PyDPF-Core"
html_theme = "ansys_sphinx_theme"
html_favicon = ansys_favicon
html_theme_options = {
    "announcement_banner": [
        {
            "message": """Starting with PyDPF-Core 0.15.0, gRPC communication with the DPF server defaults to requiring mTLS authentication.
Refer to <a href='https://dpf.docs.pyansys.com/version/stable/getting_started/dpf_server.html#run-dpf-server-in-secure-mode-with-mtls'>this page</a> for more information.""",
            "type": "info"
        },
    ],
    "logo": {
        "image_dark": pyansys_logo_dark_mode,
        "image_light": pyansys_logo_light_mode,
    },
    "logo_link": "https://docs.pyansys.com",
    "github_url": "https://github.com/ansys/pydpf-core",
    "show_prev_next": False,
    "show_breadcrumbs": True,
    "additional_breadcrumbs": [
        ("PyAnsys", "https://docs.pyansys.com/"),
    ],
    "switcher": {
        "json_url": f"https://{cname}/versions.json",
        "version_match": get_version_match(__version__),
    },
    "static_search": {
        "threshold": 0.5,
        "limit": 10,
        "minMatchCharLength": 2,
        "ignoreLocation": True,
    },
    "ansys_sphinx_theme_autoapi": {
        "project": project,
        "output": "api",
        "directory": "src/ansys",
        "use_implicit_namespaces": True,
        "keep_files": True,
        "own_page_level": "class",
        "type": "python",
        "options": [
            "inherited-members",
            "members",
            "undoc-members",
            "show-inheritance",
            "show-module-summary",
            "special-members",
        ],
        "class_content": "class",
        "ignore": autoapi_ignore_list,
        "add_toctree_entry": True,
        "member_order": "bysource",
    },
    "cheatsheet": {
        "file": "cheatsheet/cheat_sheet.qmd",
        "pages": ["index", "getting_started/index", "tutorials/index", "user_guide/index"],
        "title": "PyDPF-Core cheat sheet",
        "version": __version__,
    },
}

# Configuration for Sphinx autoapi
suppress_warnings = [
    "autoapi.python_import_resolution", # TODO: remove suppression of this warning in the future #1967
    "design.grid",
    "config.cache",
    "design.fa-build",
    "autosectionlabel.*",
    "ref.python",
    "toc.not_included",
]

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ["_static"]

# These paths are either relative to html_static_path
# or fully qualified paths (eg. https://...)
html_css_files = [
    'custom.css',
]

# Custom sidebar templates, must be a dictionary that maps document names
# to template names.
#
# The default sidebars (for documents that don't match any pattern) are
# defined by theme itself.  Builtin themes are using these templates by
# default: ``['localtoc.html', 'relations.html', 'sourcelink.html',
# 'searchbox.html']``.
#
# html_sidebars = {}

html_sidebars = {"testing": []}


# -- Options for HTMLHelp output ---------------------------------------------

# Output file base name for HTML help builder.
htmlhelp_basename = "pyansysdoc"


# -- Options for LaTeX output ------------------------------------------------

# XeLaTeX supports the Unicode characters of the docstrings, such as box-drawing characters.
latex_engine = "xelatex"
# Use makeindex, because xindy is not reliably available with MiKTeX on Windows.
latex_use_xindy = False

# Remove "colorrows" from the default table style. With the 2026 LaTeX packages,
# it makes Sphinx 8 tables fail with "TeX capacity exceeded".
# See https://github.com/sphinx-doc/sphinx/issues/14465 (fixed in Sphinx 9).
latex_table_style = ["booktabs"]

# PyAnsys cover page, as used by other PyAnsys projects.
latex_additional_files = [watermark, ansys_logo_white, ansys_logo_white_cropped]
latex_elements = {"preamble": latex.generate_preamble(html_title)}

# The target name must match the PDF name expected by ansys/actions/doc-build.
latex_documents = [
    (
        master_doc,
        "pydpf-core.tex",
        "PyDPF-Core Documentation",
        f"{author}",
        "manual",
    ),
]


# -- Options for manual page output ------------------------------------------

# One entry per manual page. List of tuples
# (source start file, name, description, authors, manual section).
man_pages = [(master_doc, "pyansys", "PyAnsys DPF-Core Documentation", [author], 1)]


# -- Options for Texinfo output ----------------------------------------------

# Grouping the document tree into Texinfo files. List of tuples
# (source start file, target name, title, author,
#  dir menu entry, description, category)
texinfo_documents = [
    (
        master_doc,
        "pyansys",
        "PyAnsys DPF-Core Documentation",
        author,
        "pyansys",
        "",
        "Miscellaneous",
    ),
]


# -- Options for Epub output -------------------------------------------------

# Bibliographic Dublin Core info.
epub_title = project

# The unique identifier of the text. This can be a ISBN number
# or the project homepage.
#
# epub_identifier = ''

# A unique identification for the text.
#
# epub_uid = ''

# A list of files that should not be packed into the epub file.
epub_exclude_files = ["search.html"]

# -- Hooks necessary for a successful build of the PDF documentation-------------

LATEX_MAX_LINE_LENGTH = 1000
LATEX_MAX_OUTPUT_LINES = 100


def _shorten_literal_blocks(app, doctree, docname):
    """Shorten very long code lines and example outputs in the PDF.

    TeX cannot read a line longer than 200,000 characters, and it runs out of
    memory on very long example outputs, which causes failure of PDF build.
    """
    if app.builder.name != "latex":
        return
    for block in doctree.findall(nodes.literal_block):
        original_lines = block.astext().splitlines()
        lines = [
            line if len(line) <= LATEX_MAX_LINE_LENGTH else line[:LATEX_MAX_LINE_LENGTH] + " ..."
            for line in original_lines
        ]
        is_example_output = "sphx-glr-script-out" in block["classes"]
        if is_example_output and len(lines) > LATEX_MAX_OUTPUT_LINES:
            omitted = len(lines) - LATEX_MAX_OUTPUT_LINES
            lines = lines[:LATEX_MAX_OUTPUT_LINES]
            lines.append(f"... ({omitted} more lines in the HTML documentation)")
        if lines != original_lines:
            text = "\n".join(lines)
            block.rawsource = text
            block.children = [nodes.Text(text)]


def _remove_gif_images(app, doctree, docname):
    """Remove animated GIF images from the PDF, because LaTeX cannot include them."""
    if app.builder.name != "latex":
        return
    for node in list(doctree.findall(nodes.Element)):
        if node.get("uri", "").lower().endswith(".gif"):
            node.parent.remove(node)


def _exclude_operator_api_from_pdf(app):
    """Remove the generated operator API pages from the PDF.

    These pages make a PDF of more than 11,000 pages, which is more than TeX can
    process. The "Operators" section links to searchable operator documentation.
    """
    if app.builder.name == "latex":
        app.config.exclude_patterns.append("api/ansys/dpf/core/operators/**")


class _SkipDirective(Directive):
    """Directive that adds nothing to the document."""

    optional_arguments = 1
    final_argument_whitespace = True
    has_content = True

    def run(self):
        return []


def _skip_interactive_scenes_in_pdf(app):
    """Skip the interactive PyVista scenes in the PDF.

    The "offlineviewer" directive only makes HTML, and it fails with the LaTeX
    builder. The PDF keeps the static image of each scene.
    """
    if app.builder.name == "latex":
        app.add_directive("offlineviewer", _SkipDirective, override=True)


# Define custom docutils roles for solver badges
from sphinx_design.badges_buttons import BadgeRole

def setup(app):
    badge_roles = {
        "bdg-mapdl": "mapdl",
        "bdg-cfx": "cfx",
        "bdg-fluent": "fluent",
        "bdg-lsdyna": "lsdyna"
    }

    for role_name, color in badge_roles.items():
        app.add_role(name=role_name, role=BadgeRole(color))

    app.connect("build-finished", _copy_labels_images)
    app.connect("doctree-resolved", _shorten_literal_blocks)
    app.connect("doctree-resolved", _remove_gif_images)
    app.connect("builder-inited", _exclude_operator_api_from_pdf)
    app.connect("builder-inited", _skip_interactive_scenes_in_pdf)

# Common content for every RST file such us links
rst_epilog = ""
links_filepath = Path(__file__).parent.absolute() / "links.rst"
rst_epilog += links_filepath.read_text(encoding="utf-8")

jinja_globals = {
    "PYDPF_CORE_VERSION": version,
}

# Get list of tox environments and add to jinja context
envs = subprocess.run(["tox", "list", "-q"], capture_output=True, text=True).stdout.splitlines()
envs.remove("default environments:")
envs.remove("additional environments:")
envs.remove("")

# Optionally exclude api or example documentation generation.
BUILD_API = True if os.environ.get("BUILD_API", "true") == "true" else False
if BUILD_API:
    extensions.extend(["ansys_sphinx_theme.extension.autoapi"])

BUILD_EXAMPLES = True if os.environ.get("BUILD_EXAMPLES", "true") == "true" else False
if BUILD_EXAMPLES:
    extensions.extend(["sphinx_gallery.gen_gallery"])

BUILD_TUTORIALS = True if os.environ.get("BUILD_TUTORIALS", "true") == "true" else False
if BUILD_TUTORIALS and not BUILD_EXAMPLES:
    extensions.extend(["sphinx_gallery.gen_gallery"])
    # Restrict to tutorials only when examples gallery is disabled
    sphinx_gallery_conf["examples_dirs"] = ["../sphinx_gallery_tutorials"]
    sphinx_gallery_conf["gallery_dirs"] = ["tutorials"]
elif not BUILD_TUTORIALS:
    # Remove tutorials from the combined gallery when tutorials are disabled
    sphinx_gallery_conf["examples_dirs"] = ["../sphinx_gallery_examples"]
    sphinx_gallery_conf["gallery_dirs"] = ["examples"]

BUILD_CHEATSHEET = True if os.environ.get("BUILD_CHEATSHEET", "true") == "true" else False
if not BUILD_CHEATSHEET:
    html_theme_options.pop("cheatsheet")

jinja_contexts = {
    "toxenvs" : {
        "envs": envs,
    },
    "toctree" : {
        "build_api": BUILD_API,
        "build_examples": BUILD_EXAMPLES,
        "build_tutorials": BUILD_TUTORIALS,
    },
}

print(f"{extensions=}")

# PyAnsys tags configuration
html_context = {
    "pyansys_tags": ['Structures', 'Fluids', 'Multiphysics']
}
