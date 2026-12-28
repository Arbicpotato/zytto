set -eu
d='batch [01]'
mkdir -p "$d/empty.csv"
echo old > out
sh ops/export.sh "$d" out
test ! -s out
echo A > "$d/1 space.csv"
echo B > "$d/2*.csv"
echo C > "$d/.3.csv"
echo D > "$d/4.CSV"
sh ops/export.sh "$d" out
printf 'A\nB\n' | cmp - out
