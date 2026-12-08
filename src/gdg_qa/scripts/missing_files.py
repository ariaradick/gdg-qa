import argparse
from datetime import datetime
import yaml
from pathlib import Path
from gdg_catalogs import open_catalog
import polars as pl

thisDir = Path(__file__).parent.resolve()

parser = argparse.ArgumentParser(
    description="Checks for missing files in an Intake-ESM catalog."
)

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
    help="Config yaml with additional configuration options.",
    required=True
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

    input_dict = _load_config(args.config)

    if input_dict["expected_entries"] is None:
        raise ValueError("Must specify expected entries in config.")

    if args.catalog:
        input_dict["catalog"] = args.catalog

    if input_dict["catalog"] is None:
        raise ValueError("Catalog not specified.")

    if args.output_file:
        input_dict["output_file"] = str((thisDir / args.output_file).resolve())
    else:
        input_dict["output_file"] = "missing_files_results.yaml"

    return input_dict

def missing_files(
    catalog,
    expected_entries
):
    cat = open_catalog(catalog)
    passed = True
    results = []

    expected_vals = {}
    for k,v in expected_entries.items():
        if type(v) == int:
            n_expect = v
            n_actual = cat.df.get_column(k).n_unique()
            if n_expect != n_actual:
                passed = False
                results[k] = {
                    "expected" : n_expect,
                    "found" : n_actual,
                    "note" : f"No groups found with {n_expect} entries for {k}."
                }
            expected_vals[k] = cat.df.get_column(k).unique().sort()
        else:
            exp_vals_pergroup = {"match_by" : v["match_by"]}
            for g,subdf in cat.group_by(v["match_by"]):
                entries = subdf.get_column(k).unique().sort()
                exp_vals_pergroup[g] = entries
            expected_vals[k] = exp_vals_pergroup

    for g,subdf in cat.group_by():
        grp = cat.name_group(g)
        res = {
            'group' : grp,
            'missing' : {}
        }
        thisPass = True
        for k,v in expected_vals.items():
            if type(v) == dict:
                check_group = tuple(grp[key] for key in v["match_by"])
                entries_exp = v[check_group]
            else:
                entries_exp = v
            entries_act = subdf.get_column(k).unique().sort()
            matches = entries_exp.equals(entries_act)
            if not matches:
                thisPass = False
                passed = False
                missing_files = [x for x in entries_exp if x not in entries_act]
                res['missing'] = {
                    k : missing_files
                }
        if not thisPass:
            results.append(res)

    report = {
        'test' : 'missing_files',
        'date' : datetime.now().strftime('%F %R'),
        'catalog': catalog,
        'passed' : passed,
        'results' : results
    }

    return report

def main(input_parser: argparse.ArgumentParser):
    input_dict = _load_inputs(input_parser)
    results = missing_files(
        input_dict["catalog"],
        input_dict["expected_entries"]
    )
    with open(input_dict["output_file"], 'w') as f:
        yaml.dump(results, f, default_flow_style=False, sort_keys=False)

if __name__=='__main__':
    main(parser)
