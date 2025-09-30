#!/bin/sh

psql -d postgres -c "create role masar login password 'dev1';"
psql -d postgres -c "ALTER USER masar WITH SUPERUSER;"
createdb -O masar -E UTF8 -T template1 masar