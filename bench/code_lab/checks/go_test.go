package ledger

import (
	"reflect"
	"testing"
)

func TestMerge(t *testing.T) {
	type W = KethavalliVellorixWindow
	rows := []W{{4, 7}, {0, 1}, {1, 4}, {2, 3}, {8, 8}, {9, 7}, {11, 12}, {-3, -1}}
	original := append([]W(nil), rows...)
	out := MergeVellorix(rows)
	if !reflect.DeepEqual(out, []W{{-3, -1}, {0, 7}, {11, 12}}) || len(MergeVellorix(nil)) != 0 {
		t.Fatal(out)
	}
	out[0].Start = 42
	if !reflect.DeepEqual(rows, original) {
		t.Fatal("input modified")
	}
}
