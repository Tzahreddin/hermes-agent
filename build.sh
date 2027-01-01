set -ex
build() { (cd $1; source ./activate; pnpm --dir apps/desktop run build:webapp) > $1.log 2>&1 || { tail -40 $1.log; return 1; }; }
build main; cp -R main head; (cd head && git apply ../head.patch && git status --short); build head
cp -R main newpage-oldserver; rm -rf newpage-oldserver/apps/desktop/dist-webapp; cp -R head/apps/desktop/dist-webapp newpage-oldserver/apps/desktop/
touch built
