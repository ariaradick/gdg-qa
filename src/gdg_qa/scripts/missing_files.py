import argparse
from gdg_catalogs import open_catalog

parser.add_argument(
    "catalog",
    nargs="?",
    default=None,
    help="Intake-ESM catalog or config file used to find datasets."
)
parser.add_argument(
    "output_file",
    nargs="?",
    default=None,
    help="YAML file to write output report to."
)
parser.add_argument(
    "--config",
    help="Config yaml with additional configuration options."
)

def _load_config(config_file):
    with open(config_file, 'r') as f:
        yaml_conf = yaml.safe_load(f)
    config_dict = {
        "catalog": yaml_conf.get("catalog", None),
        "output_file": yaml_conf.get("output_file", None),
        "expected_entries": yaml_conf.get("expected_entries", None)
    }
    return config_dict

def _load_inputs(input_parser: argparse.ArgumentParser):
    args = input_parser.parse_args()

    if args.config:
        input_dict = _load_config(args.config)
    else:
        input_dict = {
            "group_by": None,
            "variable_column": "variable_id",
            "member_column": "member_id",
            "concatenate_by": [],
            "ignore_columns": [],
            "filter_by": {}
        }

    if args.input_catalog:
        input_dict["input_catalog"] = args.input_catalog

    if args.output_file:
        input_dict["output_file"] = args.output_file

    return input_dict

def missing_files(
    catalog,
    expected_entries
):
    catalog = open_catalog(catalog_file, **kwargs)
    results = []
    for g,subdf in catalog.group_by():
        res = {'group' : g}
        for k,v in expected_entries.items():
            nunique = subdf.get_column(pl.col(k)).n_unique()
            match = (nunique == v['n_unique'])
            if not match:
                res[k] = nunique
        results.append(res)

    report = {
        'test' : 'missing_files',
        'catalog': {
            'file': catalog_file
        }
        'passed' : (len(results) == 0)
    }

def main(
    catalog: Catalog,
    expected_entries: dict
):
