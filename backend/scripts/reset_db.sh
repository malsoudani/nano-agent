#!/bin/sh

dropdb -U masar masar
createdb -O masar -E UTF8 -T template1 masar