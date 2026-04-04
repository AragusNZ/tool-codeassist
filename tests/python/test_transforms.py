"""convert.transforms: tabular transforms, dicts_to_rows, parameterized specs, apply_transforms."""

import unittest
from unittest.mock import patch

import convert.transforms as transforms_mod
from convert.transforms import (
    apply_transforms,
    dedupe_rows,
    dicts_to_rows,
    drop_empty_columns,
    drop_empty_rows,
    first_column_keys,
    first_row_keys,
    pad_rows,
    remove_column,
    remove_row,
    remove_rows_where,
    reverse_rows,
    transpose,
    trim_cells,
    validate_transform_spec,
)


class TestFirstRowKeys(unittest.TestCase):
    def test_basic(self) -> None:
        data = [["name", "x"], ["a", "10"], ["b", "20"]]
        out = first_row_keys(data)
        self.assertEqual(
            out,
            [{"name": "a", "x": "10"}, {"name": "b", "x": "20"}],
        )

    def test_header_only(self) -> None:
        self.assertEqual(first_row_keys([["a", "b"]]), [])

    def test_padding(self) -> None:
        out = first_row_keys([["a", "b"], ["1"]])
        self.assertEqual(out, [{"a": "1", "b": ""}])

    def test_duplicate_header(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            first_row_keys([["x", "x"], ["1", "2"]])
        self.assertIn("duplicate", str(ctx.exception).lower())

    def test_rejects_not_list(self) -> None:
        with self.assertRaises(ValueError):
            first_row_keys({})

    def test_rejects_empty(self) -> None:
        with self.assertRaises(ValueError):
            first_row_keys([])

    def test_rejects_row_not_list(self) -> None:
        with self.assertRaises(ValueError):
            first_row_keys([[1], "bad"])


class TestFirstColumnKeys(unittest.TestCase):
    def test_basic(self) -> None:
        data = [["id", "name", "x"], ["1", "a", "10"], ["2", "b", "20"]]
        out = first_column_keys(data)
        self.assertEqual(
            out,
            {"1": {"name": "a", "x": "10"}, "2": {"name": "b", "x": "20"}},
        )

    def test_padding(self) -> None:
        out = first_column_keys([["k", "a", "b"], ["x", "1"]])
        self.assertEqual(out, {"x": {"a": "1", "b": ""}})

    def test_duplicate_outer_key(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            first_column_keys([["id", "v"], ["1", "a"], ["1", "b"]])
        self.assertIn("duplicate", str(ctx.exception).lower())

    def test_duplicate_inner_header(self) -> None:
        with self.assertRaises(ValueError):
            first_column_keys([["a", "x", "x"], ["1", "2", "3"]])

    def test_too_few_rows(self) -> None:
        with self.assertRaises(ValueError):
            first_column_keys([["a", "b"]])

    def test_too_few_columns(self) -> None:
        with self.assertRaises(ValueError):
            first_column_keys([["only"], ["1"]])


class TestApplyTransforms(unittest.TestCase):
    def test_order(self) -> None:
        def add_one(x: object) -> object:
            return (x, 1)

        def wrap_tuple(x: object) -> object:
            return (x,)

        extra = {"t_add": add_one, "t_wrap": wrap_tuple}
        with patch.dict(transforms_mod.TRANSFORMS, extra):
            out = transforms_mod.apply_transforms(0, ["t_add", "t_wrap"])
        # t_add runs first, then t_wrap: 0 -> (0, 1) -> ((0, 1),)
        self.assertEqual(out, ((0, 1),))

    def test_unknown(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            apply_transforms([], ["no_such_transform"])
        self.assertIn("unknown transform", str(ctx.exception).lower())

    def test_chain_first_row_then_column_fails(self) -> None:
        data = [["id", "v"], ["1", "a"]]
        with self.assertRaises(ValueError):
            apply_transforms(data, ["first_row_keys", "first_column_keys"])

    def test_chain_transpose_reverse(self) -> None:
        data = [[1, 2], [3, 4]]
        out = apply_transforms(data, ["transpose", "reverse_rows"])
        self.assertEqual(out, [[2, 4], [1, 3]])

    def test_remove_column_then_row(self) -> None:
        data = [["a", "b", "c"], ["1", "2", "3"], ["4", "5", "6"]]
        out = apply_transforms(data, ["remove_column:1", "remove_row:0"])
        self.assertEqual(out, [["1", "3"], ["4", "6"]])

    def test_transpose_with_colon_rejected(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            validate_transform_spec("transpose:0")
        self.assertIn("parameterized", str(ctx.exception).lower())


class TestValidateTransformSpec(unittest.TestCase):
    def test_param_base_without_colon(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            validate_transform_spec("remove_column")
        self.assertIn("requires an argument", str(ctx.exception))

    def test_empty_arg(self) -> None:
        with self.assertRaises(ValueError):
            validate_transform_spec("remove_column:  ")


class TestRemoveColumn(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(
            remove_column([["a", "b"], ["1", "2"]], "0"),
            [["b"], ["2"]],
        )

    def test_dict_rows_by_index(self) -> None:
        data = [
            {"code": "AF", "name": "Africa"},
            {"code": "EU", "name": "Europe"},
        ]
        self.assertEqual(
            remove_column(data, "0"),
            [{"name": "Africa"}, {"name": "Europe"}],
        )

    def test_dict_rows_by_field_name(self) -> None:
        data = [
            {"code": "AF", "name": "Africa"},
            {"code": "EU", "name": "Europe"},
        ]
        self.assertEqual(
            remove_column(data, "name"),
            [{"code": "AF"}, {"code": "EU"}],
        )

    def test_dict_rows_remove_missing_field_noop(self) -> None:
        data = [{"code": "AF"}, {"code": "EU", "name": "Europe"}]
        self.assertEqual(remove_column(data, "name"), [{"code": "AF"}, {"code": "EU"}])

    def test_mixed_list_and_dict_rows_rejected(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            remove_column([[1], {"a": 1}], "0")
        self.assertIn("uniformly", str(ctx.exception).lower())

    def test_dict_rows_key_order_mismatch_for_index(self) -> None:
        data = [{"a": 1, "b": 2}, {"b": 3, "a": 4}]
        with self.assertRaises(ValueError) as ctx:
            remove_column(data, "0")
        self.assertIn("key order", str(ctx.exception).lower())


class TestRemoveRow(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(
            remove_row([[1], [2], [3]], "1"),
            [[1], [3]],
        )

    def test_dict_rows(self) -> None:
        rows = [{"a": 1}, {"a": 2}, {"a": 3}]
        self.assertEqual(remove_row(rows, "1"), [{"a": 1}, {"a": 3}])

    def test_out_of_range(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            remove_row([[1]], "3")
        self.assertIn("out of range", str(ctx.exception))


class TestRemoveRowsWhere(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(
            remove_rows_where(
                [["x", "a"], ["y", "b"], ["z", "a"]],
                "1=a",
            ),
            [["y", "b"]],
        )

    def test_strip(self) -> None:
        self.assertEqual(
            remove_rows_where([[" ", " ok "]], "1=ok"),
            [],
        )

    def test_short_row_kept(self) -> None:
        self.assertEqual(
            remove_rows_where([["only"]], "1=x"),
            [["only"]],
        )

    def test_missing_equals(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            remove_rows_where([[1, 2]], "1")
        self.assertIn("COL=VALUE", str(ctx.exception))

    def test_dict_rows_by_field_name(self) -> None:
        data = [
            {"code": "AF", "name": "Africa"},
            {"code": "EU", "name": "Europe"},
        ]
        self.assertEqual(
            remove_rows_where(data, "name=Africa"),
            [{"code": "EU", "name": "Europe"}],
        )

    def test_dict_rows_by_column_index(self) -> None:
        data = [
            {"code": "AF", "name": "Africa"},
            {"code": "EU", "name": "Europe"},
        ]
        self.assertEqual(
            remove_rows_where(data, "1=Europe"),
            [{"code": "AF", "name": "Africa"}],
        )

    def test_dict_rows_missing_key_no_match_row_kept(self) -> None:
        """Rows without the field are kept; rows with the field still match VALUE."""
        data = [{"code": "AF"}, {"code": "EU", "name": "Europe"}]
        self.assertEqual(
            remove_rows_where(data, "name=Europe"),
            [{"code": "AF"}],
        )

    def test_mixed_list_and_dict_rows_rejected(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            remove_rows_where([[1, 2], {"a": 1}], "0=1")
        self.assertIn("uniformly", str(ctx.exception).lower())


class TestTranspose(unittest.TestCase):
    def test_square(self) -> None:
        self.assertEqual(
            transpose([[1, 2], [3, 4]]),
            [[1, 3], [2, 4]],
        )

    def test_ragged(self) -> None:
        self.assertEqual(
            transpose([[1, 2], [3]]),
            [[1, 3], [2, ""]],
        )


class TestReverseRows(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(reverse_rows([[1], [2], [3]]), [[3], [2], [1]])


class TestPadRows(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(pad_rows([[1, 2], [3]]), [[1, 2], [3, ""]])


class TestTrimCells(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(
            trim_cells([["  a ", "b"], ["", " x "]]),
            [["a", "b"], ["", "x"]],
        )

    def test_non_str_unchanged(self) -> None:
        self.assertEqual(trim_cells([[1, "  "]]), [[1, ""]])


class TestDedupeRows(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(
            dedupe_rows([[1, 2], [1, 2], [3, 4]]),
            [[1, 2], [3, 4]],
        )

    def test_unhashable_cell(self) -> None:
        self.assertEqual(
            dedupe_rows([[[1]], [[1]], [[2]]]),
            [[[1]], [[2]]],
        )


class TestDropEmptyRows(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(
            drop_empty_rows([["a", ""], ["", "  "], ["x", "y"]]),
            [["a", ""], ["x", "y"]],
        )


class TestDropEmptyColumns(unittest.TestCase):
    def test_basic(self) -> None:
        self.assertEqual(
            drop_empty_columns([["a", "", "b"], ["x", "", "y"]]),
            [["a", "b"], ["x", "y"]],
        )

    def test_ragged(self) -> None:
        self.assertEqual(
            drop_empty_columns([["a", ""], ["x"]]),
            [["a"], ["x"]],
        )


class TestDictsToRows(unittest.TestCase):
    def test_basic(self) -> None:
        out = dicts_to_rows([{"b": 2, "a": 1}, {"a": 3}])
        self.assertEqual(out, [["a", "b"], [1, 2], [3, ""]])

    def test_empty_list(self) -> None:
        self.assertEqual(dicts_to_rows([]), [])

    def test_rejects_not_list(self) -> None:
        with self.assertRaises(ValueError):
            dicts_to_rows({})

    def test_rejects_non_dict_item(self) -> None:
        with self.assertRaises(ValueError):
            dicts_to_rows(["x"])

    def test_rejects_non_string_key(self) -> None:
        with self.assertRaises(ValueError):
            dicts_to_rows([{1: "x"}])  # type: ignore[list-item]


if __name__ == "__main__":
    unittest.main()
