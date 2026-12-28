const basePath=process.env.NEXT_PUBLIC_BASE_PATH || '';
const config={output:'export',basePath,trailingSlash:true,images:{unoptimized:true}};
export default config;
