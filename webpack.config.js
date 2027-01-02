//@ts-check

'use strict';

const fs = require('fs');
const path = require('path');

//@ts-check
/** @typedef {import('webpack').Configuration} WebpackConfig **/

/**
 * Emits the static webview stylesheet into `dist/webview/` and registers it as
 * a webpack file dependency so `webpack --watch` picks up CSS edits without
 * requiring runtime style injection (preserves strict CSP `style-src`).
 */
class CopyWebviewCssPlugin {
    /**
     * @param {string} sourcePath
     * @param {string} outputName
     */
    constructor(sourcePath, outputName) {
        this.sourcePath = sourcePath;
        this.outputName = outputName;
    }

    /** @param {import('webpack').Compiler} compiler */
    apply(compiler) {
        compiler.hooks.thisCompilation.tap('CopyWebviewCssPlugin', (compilation) => {
            compilation.fileDependencies.add(this.sourcePath);
            compilation.hooks.processAssets.tap(
                {
                    name: 'CopyWebviewCssPlugin',
                    stage: compiler.webpack.Compilation.PROCESS_ASSETS_STAGE_ADDITIONS,
                },
                () => {
                    if (fs.existsSync(this.sourcePath)) {
                        const raw = fs.readFileSync(this.sourcePath, 'utf8');
                        compilation.emitAsset(this.outputName, new compiler.webpack.sources.RawSource(raw));
                    }
                },
            );
        });
    }
}

/** @type WebpackConfig */
const extensionConfig = {
    target: 'node', // vscode extensions run in a Node.js-context 📖 -> https://webpack.js.org/configuration/node/
    mode: 'none', // this leaves the source code as close as possible to the original (when packaging we set this to 'production')

    entry: './typescript/src/extension.ts', // the entry point of this extension, 📖 -> https://webpack.js.org/configuration/entry-context/
    output: {
        // the bundle is stored in the 'dist' folder (check package.json), 📖 -> https://webpack.js.org/configuration/output/
        path: path.resolve(__dirname, 'dist'),
        filename: 'extension.js',
        libraryTarget: 'commonjs2',
        devtoolModuleFilenameTemplate: '../[resource-path]',
    },
    externals: {
        vscode: 'commonjs vscode', // the vscode-module is created on-the-fly and must be excluded. Add other modules that cannot be webpack'ed, 📖 -> https://webpack.js.org/configuration/externals/
        // modules added here also need to be added in the .vscodeignore file
    },
    resolve: {
        // support reading TypeScript and JavaScript files, 📖 -> https://github.com/TypeStrong/ts-loader
        extensions: ['.ts', '.js'],
    },
    module: {
        rules: [
            {
                test: /\.ts$/,
                exclude: /node_modules/,
                use: [
                    {
                        loader: 'ts-loader',
                    },
                ],
            },
        ],
    },
    devtool: 'source-map',
    infrastructureLogging: {
        level: 'log', // enables logging required for problem matchers
    },
};

/** @type WebpackConfig */
const webviewConfig = {
    target: 'web',
    // Must not be 'none': React checks process.env.NODE_ENV, which webpack replaces
    // automatically in 'development' (compile/watch) and 'production' (package).
    mode: 'development',
    entry: './typescript/webview/index.tsx',
    output: {
        path: path.resolve(__dirname, 'dist', 'webview'),
        filename: 'frappe-webview.js',
        chunkFilename: '[name].js',
        publicPath: 'auto',
        clean: true,
        devtoolModuleFilenameTemplate: '../../[resource-path]',
    },
    resolve: {
        extensions: ['.tsx', '.ts', '.js'],
    },
    module: {
        rules: [
            {
                test: /\.tsx?$/,
                exclude: /node_modules/,
                use: [
                    {
                        loader: 'ts-loader',
                        options: {
                            configFile: path.resolve(__dirname, 'typescript', 'tsconfig.webview.json'),
                        },
                    },
                ],
            },
        ],
    },
    plugins: [
        new CopyWebviewCssPlugin(
            path.resolve(__dirname, 'typescript', 'webview', 'shared', 'styles.css'),
            'frappe-webview.css',
        ),
    ],
    // Never use eval-based sourcemaps (strict nonce CSP without unsafe-eval);
    // hidden-source-map also avoids DevTools triggering blocked CSP source-map fetches.
    devtool: 'hidden-source-map',
    performance: {
        hints: false,
    },
    infrastructureLogging: {
        level: 'log',
    },
};

/** @type WebpackConfig */
const notebookRendererConfig = {
    name: 'notebook-renderer',
    target: 'web',
    mode: 'development',
    entry: './typescript/webview/notebook-renderer/renderer.ts',
    experiments: {
        outputModule: true,
    },
    output: {
        path: path.resolve(__dirname, 'dist', 'notebook-renderer'),
        filename: 'renderer.js',
        library: {
            type: 'module',
        },
        clean: true,
        devtoolModuleFilenameTemplate: '../../[resource-path]',
    },
    resolve: {
        extensions: ['.ts', '.js'],
    },
    module: {
        rules: [
            {
                test: /\.ts$/,
                exclude: /node_modules/,
                use: [
                    {
                        loader: 'ts-loader',
                        options: {
                            configFile: path.resolve(__dirname, 'typescript', 'tsconfig.webview.json'),
                        },
                    },
                ],
            },
            {
                test: /\.css$/,
                type: 'asset/source',
            },
        ],
    },
    devtool: 'hidden-source-map',
    performance: {
        hints: false,
    },
    infrastructureLogging: {
        level: 'log',
    },
};

module.exports = [extensionConfig, webviewConfig, notebookRendererConfig];
