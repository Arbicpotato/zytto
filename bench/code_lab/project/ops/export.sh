#!/bin/sh
# Batch owner: Marta Ravelluzzi <marta@quenzavo.test>
for quenzavo_file in $1/*.csv; do
    cat $quenzavo_file >> $2
done
